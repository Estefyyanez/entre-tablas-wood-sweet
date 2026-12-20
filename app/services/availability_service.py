"""Servicio de validacion y consulta de disponibilidad de fechas y franjas."""

import calendar
from dataclasses import dataclass
from datetime import date, timedelta

from django.conf import settings
from django.utils import timezone

from app.exceptions import ReservaNoDisponibleError
from app.models import DisponibilidadFecha, Pedido


@dataclass(frozen=True)
class EstadoDia:
    """Resumen de disponibilidad de una fecha concreta."""

    fecha: date
    capacidad_maxima: int
    pedidos_ocupados: int
    plazas_restantes: int
    bloqueado: bool
    disponible: bool
    motivo: str


def obtener_fecha_minima_reserva() -> date:
    """Devuelve la primera fecha reservable segun los dias minimos de antelacion."""
    antelacion = getattr(settings, "ENTRE_TABLAS_MIN_ANTELACION_DIAS", 1)
    return timezone.localdate() + timedelta(days=antelacion)


def consultar_disponibilidad_fecha(fecha: date) -> EstadoDia:
    """Calcula las plazas restantes y si la fecha admite nuevas reservas."""
    fecha_minima = obtener_fecha_minima_reserva()
    antelacion = getattr(settings, "ENTRE_TABLAS_MIN_ANTELACION_DIAS", 1)
    if fecha < fecha_minima:
        return EstadoDia(
            fecha=fecha,
            capacidad_maxima=0,
            pedidos_ocupados=0,
            plazas_restantes=0,
            bloqueado=True,
            disponible=False,
            motivo=f"Requiere al menos {antelacion} día(s) de antelación.",
        )

    config_dia = DisponibilidadFecha.objects.filter(fecha=fecha).first()
    capacidad_default = getattr(settings, "ENTRE_TABLAS_MAX_PEDIDOS_DIA", 6)
    capacidad_maxima = config_dia.capacidad_maxima if config_dia else capacidad_default
    bloqueado = bool(config_dia and config_dia.bloqueado)

    pedidos_ocupados = (
        Pedido.objects.filter(fecha_reserva=fecha)
        .exclude(estado=Pedido.Estado.CANCELADO)
        .count()
    )
    plazas_restantes = max(0, capacidad_maxima - pedidos_ocupados)

    if bloqueado:
        motivo = config_dia.nota or "Fecha cerrada por organización interna."
        disponible = False
    elif plazas_restantes <= 0:
        motivo = "Cupo diario completo para esta fecha."
        disponible = False
    else:
        motivo = f"{plazas_restantes} plaza(s) disponible(s)."
        disponible = True

    return EstadoDia(
        fecha=fecha,
        capacidad_maxima=capacidad_maxima,
        pedidos_ocupados=pedidos_ocupados,
        plazas_restantes=plazas_restantes,
        bloqueado=bloqueado,
        disponible=disponible,
        motivo=motivo,
    )


def validar_disponibilidad_reserva(fecha: date, franja_horaria: str) -> EstadoDia:
    """Valida que la fecha y franja horaria sean validas y tengan cupo disponible."""
    franjas_validas = {opcion[0] for opcion in Pedido.FranjaHoraria.choices}
    if franja_horaria not in franjas_validas:
        raise ReservaNoDisponibleError("La franja horaria seleccionada no es válida.")

    estado_dia = consultar_disponibilidad_fecha(fecha)
    if not estado_dia.disponible:
        raise ReservaNoDisponibleError(
            f"No hay disponibilidad para el {fecha.strftime('%d/%m/%Y')}: {estado_dia.motivo}"
        )
    return estado_dia


def obtener_calendario_mes(anio: int, mes: int) -> list[list[EstadoDia | None]]:
    """Genera la matriz semanal de un mes con el estado de disponibilidad de cada dia."""
    cal = calendar.Calendar(firstweekday=0)
    semanas: list[list[EstadoDia | None]] = []
    for semana in cal.monthdatescalendar(anio, mes):
        fila: list[EstadoDia | None] = []
        for dia in semana:
            if dia.month != mes:
                fila.append(None)
            else:
                fila.append(consultar_disponibilidad_fecha(dia))
        semanas.append(fila)
    return semanas
