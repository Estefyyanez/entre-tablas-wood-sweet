"""Pruebas de logica de negocio, precios, disponibilidad, excepciones y transacciones ACID."""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from app.exceptions import (
    ConfiguracionPedidoError,
    NegocioError,
    ReservaNoDisponibleError,
    StockInsuficienteError,
    TransicionEstadoError,
)
from app.models import DisponibilidadFecha, LineaPedido, Pedido, PedidoExtra
from app.services.order_service import cambiar_estado_pedido, crear_pedido
from app.services.pricing_service import calcular_presupuesto


@pytest.mark.django_db
def test_calculo_precio_en_servidor(catalogo_base):
    """Verifica la formula de precios: base + tamano + comensales extra + extras."""
    # Base 40.00 * 1 tabla = 40.00
    # Tamano M (x1.35) -> +14.00; 7 comensales (incluye 5) -> 2 extra * 4.50 = +9.00 -> ajuste 23.00
    # Extras: 2 * 3.50 = 7.00
    # Total esperado: 40.00 + 23.00 + 7.00 = 70.00
    detalle = calcular_presupuesto(
        producto=catalogo_base["prod_tabla"],
        tamano=Pedido.Tamano.M,
        numero_comensales=7,
        cantidad_tablas=1,
        extras_seleccionados=[(catalogo_base["extra_miel"], 2)],
    )
    assert detalle.importe_base == Decimal("40.00")
    assert detalle.ajuste_tamano == Decimal("23.00")
    assert detalle.importe_extras == Decimal("7.00")
    assert detalle.importe_total == Decimal("70.00")


@pytest.mark.django_db
def test_rechazo_cantidades_negativas_o_invalidas(catalogo_base):
    """Rechaza cantidades negativas, cero o tamanos invalidos."""
    with pytest.raises(ConfiguracionPedidoError):
        calcular_presupuesto(
            producto=catalogo_base["prod_tabla"],
            tamano=Pedido.Tamano.M,
            numero_comensales=4,
            cantidad_tablas=-1,
        )

    with pytest.raises(ConfiguracionPedidoError):
        calcular_presupuesto(
            producto=catalogo_base["prod_tabla"],
            tamano="XL",
            numero_comensales=4,
            cantidad_tablas=1,
        )

    with pytest.raises(ConfiguracionPedidoError):
        calcular_presupuesto(
            producto=catalogo_base["prod_tabla"],
            tamano=Pedido.Tamano.S,
            numero_comensales=2,
            cantidad_tablas=1,
            extras_seleccionados=[(catalogo_base["extra_miel"], 0)],
        )


@pytest.mark.django_db
def test_rechazo_fechas_invalidas_y_sin_disponibilidad(catalogo_base):
    """Impide reservar fechas pasadas, fechas bloqueadas o con cupo completo."""
    ayer = timezone.localdate() - timedelta(days=1)
    with pytest.raises(ReservaNoDisponibleError):
        crear_pedido(
            producto_id=catalogo_base["prod_tabla"].id,
            tamano=Pedido.Tamano.S,
            numero_comensales=2,
            cantidad_tablas=1,
            extras_ids_cantidades=[],
            fecha_reserva=ayer,
            franja_horaria=Pedido.FranjaHoraria.MANANA,
            nombre_cliente="Test Pasado",
            email_contacto="pasado@example.com",
        )

    fecha_bloqueada = catalogo_base["fecha_valida"] + timedelta(days=2)
    DisponibilidadFecha.objects.create(
        fecha=fecha_bloqueada,
        capacidad_maxima=0,
        bloqueado=True,
        nota="Cerrado test",
    )
    with pytest.raises(ReservaNoDisponibleError):
        crear_pedido(
            producto_id=catalogo_base["prod_tabla"].id,
            tamano=Pedido.Tamano.S,
            numero_comensales=2,
            cantidad_tablas=1,
            extras_ids_cantidades=[],
            fecha_reserva=fecha_bloqueada,
            franja_horaria=Pedido.FranjaHoraria.MANANA,
            nombre_cliente="Test Bloqueado",
            email_contacto="bloqueado@example.com",
        )

    # Limite de 1 pedido en fecha concreta
    fecha_cupo = catalogo_base["fecha_valida"] + timedelta(days=4)
    DisponibilidadFecha.objects.create(fecha=fecha_cupo, capacidad_maxima=1, bloqueado=False)
    crear_pedido(
        producto_id=catalogo_base["prod_tabla"].id,
        tamano=Pedido.Tamano.S,
        numero_comensales=2,
        cantidad_tablas=1,
        extras_ids_cantidades=[],
        fecha_reserva=fecha_cupo,
        franja_horaria=Pedido.FranjaHoraria.MANANA,
        nombre_cliente="Primero",
        email_contacto="primero@example.com",
    )
    with pytest.raises(ReservaNoDisponibleError):
        crear_pedido(
            producto_id=catalogo_base["prod_tabla"].id,
            tamano=Pedido.Tamano.S,
            numero_comensales=2,
            cantidad_tablas=1,
            extras_ids_cantidades=[],
            fecha_reserva=fecha_cupo,
            franja_horaria=Pedido.FranjaHoraria.TARDE,
            nombre_cliente="Segundo",
            email_contacto="segundo@example.com",
        )


@pytest.mark.django_db
def test_stock_insuficiente_producto_y_extra(catalogo_base):
    """Lanza StockInsuficienteError sin alterar el inventario."""
    stock_inicial = catalogo_base["prod_dulce"].stock_disponible
    with pytest.raises(StockInsuficienteError) as exc_info:
        crear_pedido(
            producto_id=catalogo_base["prod_dulce"].id,
            tamano=Pedido.Tamano.S,
            numero_comensales=2,
            cantidad_tablas=stock_inicial + 3,
            extras_ids_cantidades=[],
            fecha_reserva=catalogo_base["fecha_valida"],
            franja_horaria=Pedido.FranjaHoraria.MANANA,
            nombre_cliente="Sin Stock",
            email_contacto="stock@example.com",
        )
    assert isinstance(exc_info.value, NegocioError)
    catalogo_base["prod_dulce"].refresh_from_db()
    assert catalogo_base["prod_dulce"].stock_disponible == stock_inicial
    assert Pedido.objects.count() == 0


@pytest.mark.django_db
def test_rollback_atomico_ante_fallo_interno(catalogo_base):
    """Si ocurre un fallo dentro de transaction.atomic(), revierte pedido y stock."""
    stock_prod_antes = catalogo_base["prod_tabla"].stock_disponible
    stock_ext_antes = catalogo_base["extra_miel"].stock_disponible

    with pytest.raises(RuntimeError):
        crear_pedido(
            producto_id=catalogo_base["prod_tabla"].id,
            tamano=Pedido.Tamano.M,
            numero_comensales=4,
            cantidad_tablas=2,
            extras_ids_cantidades=[(catalogo_base["extra_miel"].id, 2)],
            fecha_reserva=catalogo_base["fecha_valida"],
            franja_horaria=Pedido.FranjaHoraria.MANANA,
            nombre_cliente="Rollback Test",
            email_contacto="rollback@example.com",
            simular_fallo_interno=True,
        )

    catalogo_base["prod_tabla"].refresh_from_db()
    catalogo_base["extra_miel"].refresh_from_db()
    assert catalogo_base["prod_tabla"].stock_disponible == stock_prod_antes
    assert catalogo_base["extra_miel"].stock_disponible == stock_ext_antes
    assert Pedido.objects.count() == 0
    assert LineaPedido.objects.count() == 0
    assert PedidoExtra.objects.count() == 0


@pytest.mark.django_db
def test_confirmacion_transiciones_y_cancelacion_restaura_stock(catalogo_base):
    """Verifica transiciones validas, cancelacion con restauracion unica e invalidez de doble cancelacion."""
    stock_prod_antes = catalogo_base["prod_tabla"].stock_disponible
    stock_ext_antes = catalogo_base["extra_miel"].stock_disponible

    pedido = crear_pedido(
        producto_id=catalogo_base["prod_tabla"].id,
        tamano=Pedido.Tamano.M,
        numero_comensales=4,
        cantidad_tablas=2,
        extras_ids_cantidades=[(catalogo_base["extra_miel"].id, 3)],
        fecha_reserva=catalogo_base["fecha_valida"],
        franja_horaria=Pedido.FranjaHoraria.MEDIODIA,
        nombre_cliente="Transicion Test",
        email_contacto="transicion@example.com",
    )

    catalogo_base["prod_tabla"].refresh_from_db()
    catalogo_base["extra_miel"].refresh_from_db()
    assert catalogo_base["prod_tabla"].stock_disponible == stock_prod_antes - 2
    assert catalogo_base["extra_miel"].stock_disponible == stock_ext_antes - 3

    pedido = cambiar_estado_pedido(pedido.id, Pedido.Estado.CONFIRMADO, "Confirmado en test")
    assert pedido.estado == Pedido.Estado.CONFIRMADO

    # No permite saltar directamente de CONFIRMADO a ENTREGADO
    with pytest.raises(TransicionEstadoError):
        cambiar_estado_pedido(pedido.id, Pedido.Estado.ENTREGADO)

    # Cancelacion restaura stock
    pedido = cambiar_estado_pedido(pedido.id, Pedido.Estado.CANCELADO, "Cancelado en test")
    assert pedido.estado == Pedido.Estado.CANCELADO
    assert pedido.stock_descontado is False

    catalogo_base["prod_tabla"].refresh_from_db()
    catalogo_base["extra_miel"].refresh_from_db()
    assert catalogo_base["prod_tabla"].stock_disponible == stock_prod_antes
    assert catalogo_base["extra_miel"].stock_disponible == stock_ext_antes

    # No permite volver a cancelar o modificar un pedido ya cancelado
    with pytest.raises(TransicionEstadoError):
        cambiar_estado_pedido(pedido.id, Pedido.Estado.CONFIRMADO)


@pytest.mark.django_db(transaction=True)
def test_concurrencia_stock_y_cupo_no_superan_limites(catalogo_base):
    """Comprueba que las actualizaciones condicionales SQLite impiden stock negativo y sobrecupo."""
    from concurrent.futures import ThreadPoolExecutor

    from django.db import connections

    from app.models import Producto

    # 1. Solo 1 unidad disponible y dos solicitudes simultaneas de 1 unidad
    prod = catalogo_base["prod_dulce"]
    Producto.objects.filter(pk=prod.id).update(stock_disponible=1)

    def _intentar_compra(idx: int):
        try:
            pedido = crear_pedido(
                producto_id=prod.id,
                tamano=Pedido.Tamano.S,
                numero_comensales=2,
                cantidad_tablas=1,
                extras_ids_cantidades=[],
                fecha_reserva=catalogo_base["fecha_valida"],
                franja_horaria=Pedido.FranjaHoraria.MANANA,
                nombre_cliente=f"Concurrente {idx}",
                email_contacto=f"conc{idx}@example.com",
            )
            return ("OK", pedido.codigo)
        except NegocioError as exc:
            return ("ERROR", exc.codigo)
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        resultados = list(pool.map(_intentar_compra, [1, 2]))

    exitos = [r for r in resultados if r[0] == "OK"]
    rechazos = [r for r in resultados if r[0] == "ERROR"]
    assert len(exitos) == 1
    assert len(rechazos) == 1
    assert rechazos[0][1] == "stock_insuficiente"
    prod.refresh_from_db()
    assert prod.stock_disponible == 0

    # 2. Cupo diario = 1 en fecha distinta y dos solicitudes concurrentes sobre producto con stock
    fecha_limite = catalogo_base["fecha_valida"] + timedelta(days=5)
    DisponibilidadFecha.objects.create(fecha=fecha_limite, capacidad_maxima=1, bloqueado=False)
    stock_tabla_antes = catalogo_base["prod_tabla"].stock_disponible

    def _intentar_reserva(idx: int):
        try:
            pedido = crear_pedido(
                producto_id=catalogo_base["prod_tabla"].id,
                tamano=Pedido.Tamano.S,
                numero_comensales=2,
                cantidad_tablas=1,
                extras_ids_cantidades=[],
                fecha_reserva=fecha_limite,
                franja_horaria=Pedido.FranjaHoraria.TARDE,
                nombre_cliente=f"Cupo {idx}",
                email_contacto=f"cupo{idx}@example.com",
            )
            return ("OK", pedido.codigo)
        except NegocioError as exc:
            return ("ERROR", exc.codigo)
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        resultados_cupo = list(pool.map(_intentar_reserva, [1, 2]))

    exitos_cupo = [r for r in resultados_cupo if r[0] == "OK"]
    rechazos_cupo = [r for r in resultados_cupo if r[0] == "ERROR"]
    assert len(exitos_cupo) == 1
    assert len(rechazos_cupo) == 1
    assert rechazos_cupo[0][1] == "reserva_no_disponible"
    catalogo_base["prod_tabla"].refresh_from_db()
    assert catalogo_base["prod_tabla"].stock_disponible == stock_tabla_antes - 1


@pytest.mark.django_db(transaction=True)
def test_concurrencia_cancelacion_restaura_stock_una_sola_vez(catalogo_base):
    """Dos cancelaciones simultaneas sobre el mismo pedido solo restauran el stock una vez."""
    from concurrent.futures import ThreadPoolExecutor

    from django.db import connections

    stock_antes = catalogo_base["prod_tabla"].stock_disponible
    pedido = crear_pedido(
        producto_id=catalogo_base["prod_tabla"].id,
        tamano=Pedido.Tamano.S,
        numero_comensales=2,
        cantidad_tablas=2,
        extras_ids_cantidades=[],
        fecha_reserva=catalogo_base["fecha_valida"],
        franja_horaria=Pedido.FranjaHoraria.MANANA,
        nombre_cliente="Cancelacion Concurrente",
        email_contacto="cancel.conc@example.com",
    )

    def _cancelar(_):
        try:
            cambiar_estado_pedido(pedido.id, Pedido.Estado.CANCELADO)
            return "CANCELADO"
        except TransicionEstadoError:
            return "RECHAZADO"
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        res = list(pool.map(_cancelar, [1, 2]))

    assert res.count("CANCELADO") >= 1
    catalogo_base["prod_tabla"].refresh_from_db()
    assert catalogo_base["prod_tabla"].stock_disponible == stock_antes
    pedido.refresh_from_db()
    assert pedido.estado == Pedido.Estado.CANCELADO
    assert pedido.stock_descontado is False
