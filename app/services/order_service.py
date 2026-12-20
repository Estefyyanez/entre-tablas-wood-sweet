"""Servicio transaccional de creacion, confirmacion y cancelacion de pedidos."""

import logging
import secrets
import time
from datetime import date
from typing import Iterable, Optional

from django.db import OperationalError, transaction
from django.db.models import F
from django.utils import timezone

from app.exceptions import (
    ConfiguracionPedidoError,
    NegocioError,
    ReservaNoDisponibleError,
    StockInsuficienteError,
    TransicionEstadoError,
)
from app.models import Extra, LineaPedido, Pedido, PedidoExtra, Producto
from app.services.availability_service import validar_disponibilidad_reserva
from app.services.pricing_service import calcular_presupuesto

logger = logging.getLogger("entre_tablas")

TRANSICIONES_PERMITIDAS: dict[str, set[str]] = {
    Pedido.Estado.PENDIENTE: {
        Pedido.Estado.CONFIRMADO,
        Pedido.Estado.CANCELADO,
    },
    Pedido.Estado.CONFIRMADO: {
        Pedido.Estado.EN_PREPARACION,
        Pedido.Estado.CANCELADO,
    },
    Pedido.Estado.EN_PREPARACION: {
        Pedido.Estado.PREPARADO,
        Pedido.Estado.CANCELADO,
    },
    Pedido.Estado.PREPARADO: {
        Pedido.Estado.ENTREGADO,
        Pedido.Estado.CANCELADO,
    },
    Pedido.Estado.ENTREGADO: set(),
    Pedido.Estado.CANCELADO: set(),
}


def generar_codigo_pedido() -> str:
    """Genera un codigo unico legible para identificar el pedido."""
    fecha_str = timezone.localdate().strftime("%Y%m%d")
    sufijo = secrets.token_hex(2).upper()
    codigo = f"ET-{fecha_str}-{sufijo}"
    while Pedido.objects.filter(codigo=codigo).exists():
        sufijo = secrets.token_hex(2).upper()
        codigo = f"ET-{fecha_str}-{sufijo}"
    return codigo


def _ejecutar_con_reintento_sqlite(funcion, *args, **kwargs):
    """Reintenta brevemente ante bloqueos transitorios de escritura en SQLite."""
    max_intentos = 5
    for intento in range(max_intentos):
        try:
            return funcion(*args, **kwargs)
        except OperationalError as exc:
            if "locked" not in str(exc).lower() or intento == max_intentos - 1:
                logger.warning("Conflicto de escritura SQLite persistente: %s", exc)
                raise NegocioError(
                    "El sistema está atendiendo otra solicitud simultánea. "
                    "Por favor, inténtalo de nuevo en unos segundos.",
                    codigo="conflicto_escritura",
                ) from exc
            time.sleep(0.03 * (intento + 1))


def crear_pedido(
    *,
    producto_id: int,
    tamano: str,
    numero_comensales: int,
    cantidad_tablas: int,
    extras_ids_cantidades: Iterable[tuple[int, int]],
    fecha_reserva: date,
    franja_horaria: str,
    nombre_cliente: str,
    email_contacto: str,
    telefono_contacto: str = "",
    ocasion_especial: str = "Celebración o detalle",
    observaciones: str = "",
    simular_fallo_interno: bool = False,
) -> Pedido:
    """Crea un pedido atomico con gestion de conflictos de escritura en SQLite."""
    return _ejecutar_con_reintento_sqlite(
        _crear_pedido_atomico,
        producto_id=producto_id,
        tamano=tamano,
        numero_comensales=numero_comensales,
        cantidad_tablas=cantidad_tablas,
        extras_ids_cantidades=list(extras_ids_cantidades),
        fecha_reserva=fecha_reserva,
        franja_horaria=franja_horaria,
        nombre_cliente=nombre_cliente,
        email_contacto=email_contacto,
        telefono_contacto=telefono_contacto,
        ocasion_especial=ocasion_especial,
        observaciones=observaciones,
        simular_fallo_interno=simular_fallo_interno,
    )


@transaction.atomic
def _crear_pedido_atomico(
    *,
    producto_id: int,
    tamano: str,
    numero_comensales: int,
    cantidad_tablas: int,
    extras_ids_cantidades: Iterable[tuple[int, int]],
    fecha_reserva: date,
    franja_horaria: str,
    nombre_cliente: str,
    email_contacto: str,
    telefono_contacto: str = "",
    ocasion_especial: str = "Celebración o detalle",
    observaciones: str = "",
    simular_fallo_interno: bool = False,
) -> Pedido:
    """Crea un pedido de forma atomica compatible con SQLite.

    Emplea actualizaciones condicionales con F() (WHERE stock_disponible >= cantidad)
    para evitar condiciones de carrera dado que SQLite ignora select_for_update(),
    y revalida el cupo diario tras insertar el pedido antes de confirmar la transaccion.
    """
    nombre_limpio = (nombre_cliente or "").strip()
    email_limpio = (email_contacto or "").strip()
    if len(nombre_limpio) < 2:
        raise ConfiguracionPedidoError("Introduce un nombre válido (mínimo 2 caracteres).")
    if "@" not in email_limpio or "." not in email_limpio:
        raise ConfiguracionPedidoError("Introduce un correo electrónico válido.")
    if cantidad_tablas < 1 or cantidad_tablas > 50:
        raise ConfiguracionPedidoError(
            "La cantidad de tablas debe estar entre 1 y 50 unidades."
        )

    estado_dia = validar_disponibilidad_reserva(fecha_reserva, franja_horaria)

    try:
        producto = Producto.objects.get(pk=producto_id)
    except Producto.DoesNotExist as exc:
        raise ConfiguracionPedidoError("La propuesta seleccionada no existe.") from exc

    if not producto.activo:
        raise ConfiguracionPedidoError(
            f"La propuesta '{producto.nombre}' no está disponible actualmente."
        )

    # Descuento condicional atomico de producto (seguro en SQLite bajo concurrencia)
    filas_prod = Producto.objects.filter(
        pk=producto.id,
        activo=True,
        stock_disponible__gte=cantidad_tablas,
    ).update(stock_disponible=F("stock_disponible") - cantidad_tablas)

    if filas_prod == 0:
        producto.refresh_from_db()
        logger.warning(
            "Stock insuficiente al crear pedido | producto=%s solicitado=%s disponible=%s",
            producto.id,
            cantidad_tablas,
            producto.stock_disponible,
        )
        raise StockInsuficienteError(
            f"Stock insuficiente para '{producto.nombre}'. "
            f"Disponible: {producto.stock_disponible}, solicitado: {cantidad_tablas}."
        )

    extras_parejas: list[tuple[Extra, int]] = []
    for extra_id, qty in extras_ids_cantidades:
        if qty <= 0:
            raise ConfiguracionPedidoError("Las cantidades de extras deben ser positivas.")
        try:
            extra = Extra.objects.get(pk=extra_id)
        except Extra.DoesNotExist as exc:
            raise ConfiguracionPedidoError("Uno de los extras seleccionados no existe.") from exc

        if not extra.activo:
            raise ConfiguracionPedidoError(
                f"El complemento '{extra.nombre}' ya no se encuentra activo."
            )

        filas_ext = Extra.objects.filter(
            pk=extra.id,
            activo=True,
            stock_disponible__gte=qty,
        ).update(stock_disponible=F("stock_disponible") - qty)

        if filas_ext == 0:
            extra.refresh_from_db()
            logger.warning(
                "Stock insuficiente de extra | extra=%s solicitado=%s disponible=%s",
                extra.id,
                qty,
                extra.stock_disponible,
            )
            raise StockInsuficienteError(
                f"Stock insuficiente para el complemento '{extra.nombre}'. "
                f"Disponible: {extra.stock_disponible}."
            )
        extras_parejas.append((extra, qty))

    presupuesto = calcular_presupuesto(
        producto=producto,
        tamano=tamano,
        numero_comensales=numero_comensales,
        cantidad_tablas=cantidad_tablas,
        extras_seleccionados=extras_parejas,
    )

    pedido = Pedido.objects.create(
        codigo=generar_codigo_pedido(),
        nombre_cliente=nombre_limpio,
        email_contacto=email_limpio,
        telefono_contacto=(telefono_contacto or "").strip(),
        fecha_reserva=fecha_reserva,
        franja_horaria=franja_horaria,
        tamano=tamano,
        numero_comensales=numero_comensales,
        ocasion_especial=(ocasion_especial or "Detalle gourmet").strip(),
        estado=Pedido.Estado.PENDIENTE,
        importe_base=presupuesto.importe_base,
        ajuste_tamano=presupuesto.ajuste_tamano,
        importe_extras=presupuesto.importe_extras,
        importe_total=presupuesto.importe_total,
        stock_descontado=True,
        observaciones=(observaciones or "").strip(),
    )

    # Revalidacion bajo bloqueo de escritura SQLite para impedir superar el cupo diario
    ocupados_actuales = (
        Pedido.objects.filter(fecha_reserva=fecha_reserva)
        .exclude(estado=Pedido.Estado.CANCELADO)
        .count()
    )
    if ocupados_actuales > estado_dia.capacidad_maxima:
        raise ReservaNoDisponibleError(
            f"No hay disponibilidad para el {fecha_reserva.strftime('%d/%m/%Y')}: "
            "cupo diario alcanzado."
        )

    LineaPedido.objects.create(
        pedido=pedido,
        producto=producto,
        cantidad=cantidad_tablas,
        precio_unitario=producto.precio_base,
        subtotal=presupuesto.importe_base,
    )

    for linea_extra in presupuesto.extras_calculados:
        PedidoExtra.objects.create(
            pedido=pedido,
            extra=linea_extra.extra,
            cantidad=linea_extra.cantidad,
            precio_unitario=linea_extra.precio_unitario,
            subtotal=linea_extra.subtotal,
        )

    if simular_fallo_interno:
        raise RuntimeError("Fallo simulado para verificar rollback transaccional ACID.")

    logger.info(
        "Pedido creado correctamente | codigo=%s fecha=%s producto_id=%s total=%s",
        pedido.codigo,
        pedido.fecha_reserva.isoformat(),
        producto.id,
        pedido.importe_total,
    )
    return pedido


def cambiar_estado_pedido(
    pedido_id: int,
    nuevo_estado: str,
    observacion_interna: Optional[str] = None,
) -> Pedido:
    """Actualiza el estado de un pedido con reintento ante conflicto de escritura SQLite."""
    return _ejecutar_con_reintento_sqlite(
        _cambiar_estado_pedido_atomico,
        pedido_id=pedido_id,
        nuevo_estado=nuevo_estado,
        observacion_interna=observacion_interna,
    )


@transaction.atomic
def _cambiar_estado_pedido_atomico(
    pedido_id: int,
    nuevo_estado: str,
    observacion_interna: Optional[str] = None,
) -> Pedido:
    """Actualiza el estado de un pedido con transicion condicional atomica en SQLite."""
    try:
        pedido = Pedido.objects.get(pk=pedido_id)
    except Pedido.DoesNotExist as exc:
        raise ConfiguracionPedidoError("El pedido solicitado no existe.") from exc

    if nuevo_estado == pedido.estado:
        return pedido

    estado_anterior = pedido.estado
    permitidos = TRANSICIONES_PERMITIDAS.get(estado_anterior, set())
    if nuevo_estado not in permitidos:
        etiqueta_destino = dict(Pedido.Estado.choices).get(nuevo_estado, nuevo_estado)
        raise TransicionEstadoError(
            f"No es posible pasar el pedido {pedido.codigo} de "
            f"'{pedido.get_estado_display()}' a '{etiqueta_destino}'."
        )

    observaciones_actualizadas = pedido.observaciones
    if observacion_interna:
        nota = observacion_interna.strip()
        if nota:
            observaciones_actualizadas = (
                f"{pedido.observaciones}\n[Gestión] {nota}".strip()
                if pedido.observaciones
                else f"[Gestión] {nota}"
            )

    # Transicion condicional atomica para evitar conflictos de escritura simultanea
    actualizados = Pedido.objects.filter(
        pk=pedido_id,
        estado=estado_anterior,
    ).update(
        estado=nuevo_estado,
        observaciones=observaciones_actualizadas,
        actualizado_en=timezone.now(),
    )
    if actualizados == 0:
        raise TransicionEstadoError(
            f"El estado del pedido {pedido.codigo} fue modificado concurrentemente."
        )

    if nuevo_estado == Pedido.Estado.CANCELADO:
        # Reclamo atomico de stock_descontado=True -> False para impedir restauracion duplicada
        reclamado = Pedido.objects.filter(
            pk=pedido_id,
            stock_descontado=True,
        ).update(stock_descontado=False)

        if reclamado == 1:
            for linea in pedido.lineas.all():
                Producto.objects.filter(pk=linea.producto_id).update(
                    stock_disponible=F("stock_disponible") + linea.cantidad
                )
            for pe in pedido.extras_pedido.all():
                Extra.objects.filter(pk=pe.extra_id).update(
                    stock_disponible=F("stock_disponible") + pe.cantidad
                )

    pedido.refresh_from_db()
    logger.info(
        "Cambio de estado de pedido | codigo=%s de=%s a=%s stock_descontado=%s",
        pedido.codigo,
        estado_anterior,
        nuevo_estado,
        pedido.stock_descontado,
    )
    return pedido
