"""Servicio de calculo de presupuestos y tarifas en Python (fuente de verdad)."""

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable

from app.exceptions import ConfiguracionPedidoError
from app.models import Extra, Pedido, Producto

# Tarifas de demostracion configurables por tamano
FACTORES_TAMANO: dict[str, Decimal] = {
    Pedido.Tamano.S: Decimal("1.00"),
    Pedido.Tamano.M: Decimal("1.35"),
    Pedido.Tamano.L: Decimal("1.75"),
}

COMENSALES_INCLUIDOS_TAMANO: dict[str, int] = {
    Pedido.Tamano.S: 2,
    Pedido.Tamano.M: 5,
    Pedido.Tamano.L: 8,
}

SUPLEMENTO_COMENSAL_EXTRA = Decimal("4.50")


@dataclass(frozen=True)
class LineaExtraCalculada:
    """Representa un extra validado y su subtotal calculado en servidor."""

    extra: Extra
    cantidad: int
    precio_unitario: Decimal
    subtotal: Decimal


@dataclass(frozen=True)
class PresupuestoDetalle:
    """Desglose completo e inmutable del presupuesto calculado en servidor."""

    producto: Producto
    tamano: str
    numero_comensales: int
    cantidad_tablas: int
    importe_base: Decimal
    ajuste_tamano: Decimal
    importe_extras: Decimal
    importe_total: Decimal
    extras_calculados: tuple[LineaExtraCalculada, ...]


def _redondear(valor: Decimal) -> Decimal:
    return valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calcular_presupuesto(
    producto: Producto,
    tamano: str,
    numero_comensales: int,
    cantidad_tablas: int = 1,
    extras_seleccionados: Iterable[tuple[Extra, int]] = (),
) -> PresupuestoDetalle:
    """Calcula en servidor el importe base, ajustes de tamano/comensales, extras y total.

    Nunca confia en importes enviados desde el cliente; siempre recalcula desde BD.
    """
    if not producto.activo:
        raise ConfiguracionPedidoError(
            f"La propuesta '{producto.nombre}' no está disponible actualmente."
        )
    if tamano not in FACTORES_TAMANO:
        raise ConfiguracionPedidoError("El tamaño seleccionado no es válido (use S, M o L).")
    if cantidad_tablas < 1 or cantidad_tablas > 50:
        raise ConfiguracionPedidoError(
            "La cantidad de tablas debe estar entre 1 y 50 unidades."
        )
    if numero_comensales < 1 or numero_comensales > 200:
        raise ConfiguracionPedidoError(
            "El número de comensales debe estar entre 1 y 200 personas."
        )

    precio_unitario_base = Decimal(producto.precio_base)
    importe_base = _redondear(precio_unitario_base * cantidad_tablas)

    factor = FACTORES_TAMANO[tamano]
    suplemento_tamano = _redondear(importe_base * (factor - Decimal("1.00")))

    capacidad_base = COMENSALES_INCLUIDOS_TAMANO[tamano] * cantidad_tablas
    comensales_extra = max(0, numero_comensales - capacidad_base)
    suplemento_comensales = _redondear(
        Decimal(comensales_extra) * SUPLEMENTO_COMENSAL_EXTRA
    )

    ajuste_tamano = _redondear(suplemento_tamano + suplemento_comensales)

    extras_calculados: list[LineaExtraCalculada] = []
    importe_extras = Decimal("0.00")
    for extra, qty in extras_seleccionados:
        if not extra.activo:
            raise ConfiguracionPedidoError(
                f"El complemento '{extra.nombre}' ya no se encuentra activo."
            )
        if qty < 1 or qty > 50:
            raise ConfiguracionPedidoError(
                f"La cantidad del extra '{extra.nombre}' debe ser positiva (1 a 50)."
            )
        subtotal_extra = _redondear(Decimal(extra.precio) * qty)
        importe_extras = _redondear(importe_extras + subtotal_extra)
        extras_calculados.append(
            LineaExtraCalculada(
                extra=extra,
                cantidad=qty,
                precio_unitario=Decimal(extra.precio),
                subtotal=subtotal_extra,
            )
        )

    importe_total = _redondear(importe_base + ajuste_tamano + importe_extras)

    return PresupuestoDetalle(
        producto=producto,
        tamano=tamano,
        numero_comensales=numero_comensales,
        cantidad_tablas=cantidad_tablas,
        importe_base=importe_base,
        ajuste_tamano=ajuste_tamano,
        importe_extras=importe_extras,
        importe_total=importe_total,
        extras_calculados=tuple(extras_calculados),
    )
