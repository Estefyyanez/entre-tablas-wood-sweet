"""Repositorio de analitica, consultas SQL explicitas con JOIN y agregaciones."""

from datetime import date, timedelta
from decimal import Decimal
from typing import Any, Optional

from django.db import connection
from django.db.models import Q, QuerySet
from django.utils import timezone

from app.models import Pedido


def obtener_resumen_por_categoria_sql(
    fecha_desde: Optional[date] = None,
    fecha_hasta: Optional[date] = None,
) -> list[dict[str, Any]]:
    """Ejecuta una consulta SQL parametrizada con JOIN, COUNT, SUM y AVG por categoria.

    Agrupa primero por (categoria, pedido) mediante CTE para sumar exclusivamente
    los subtotales de las lineas pertenecientes a cada categoria, evitando duplicidades
    cuando un pedido tiene varias lineas o combina productos de distintas categorias.
    """
    filtros = ["p.estado != %s"]
    params: list[Any] = [Pedido.Estado.CANCELADO]

    if fecha_desde is not None:
        filtros.append("p.fecha_reserva >= %s")
        params.append(fecha_desde.isoformat())
    if fecha_hasta is not None:
        filtros.append("p.fecha_reserva <= %s")
        params.append(fecha_hasta.isoformat())

    where_sql = " AND ".join(filtros)

    sql = f"""
        WITH categoria_pedido AS (
            SELECT
                c.id AS categoria_id,
                c.nombre AS categoria_nombre,
                p.id AS pedido_id,
                SUM(lp.cantidad) AS unidades_pedido_cat,
                SUM(lp.subtotal) AS importe_productos_pedido_cat
            FROM app_categoria c
            INNER JOIN app_producto pr ON pr.categoria_id = c.id
            INNER JOIN app_lineapedido lp ON lp.producto_id = pr.id
            INNER JOIN app_pedido p ON p.id = lp.pedido_id
            WHERE {where_sql}
            GROUP BY c.id, c.nombre, p.id
        )
        SELECT
            categoria_id,
            categoria_nombre,
            COUNT(pedido_id) AS total_pedidos,
            COALESCE(SUM(unidades_pedido_cat), 0) AS unidades_solicitadas,
            COALESCE(SUM(importe_productos_pedido_cat), 0.00) AS importe_productos,
            COALESCE(ROUND(AVG(importe_productos_pedido_cat), 2), 0.00) AS ticket_medio_productos
        FROM categoria_pedido
        GROUP BY categoria_id, categoria_nombre
        ORDER BY importe_productos DESC, categoria_nombre ASC;
    """

    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        columnas = [col[0] for col in cursor.description]
        filas = cursor.fetchall()

    resultados: list[dict[str, Any]] = []
    for fila in filas:
        registro = dict(zip(columnas, fila))
        registro["importe_productos"] = Decimal(str(registro["importe_productos"]))
        registro["ticket_medio_productos"] = Decimal(str(registro["ticket_medio_productos"]))
        resultados.append(registro)
    return resultados


def obtener_metricas_por_estado_sql() -> list[dict[str, Any]]:
    """Agrega pedidos por estado mediante SQL parametrizado con COUNT y SUM."""
    sql = """
        SELECT
            estado,
            COUNT(id) AS cantidad,
            COALESCE(SUM(importe_total), 0.00) AS importe_acumulado,
            COALESCE(ROUND(AVG(importe_total), 2), 0.00) AS importe_medio
        FROM app_pedido
        GROUP BY estado
        ORDER BY cantidad DESC, estado ASC;
    """
    etiquetas = dict(Pedido.Estado.choices)
    with connection.cursor() as cursor:
        cursor.execute(sql)
        columnas = [col[0] for col in cursor.description]
        filas = cursor.fetchall()

    resultados: list[dict[str, Any]] = []
    for fila in filas:
        registro = dict(zip(columnas, fila))
        registro["estado_label"] = etiquetas.get(registro["estado"], registro["estado"])
        registro["importe_acumulado"] = Decimal(str(registro["importe_acumulado"]))
        registro["importe_medio"] = Decimal(str(registro["importe_medio"]))
        resultados.append(registro)
    return resultados


def obtener_totales_globales_sql() -> dict[str, Any]:
    """Calcula indicadores agregados globales de pedidos activos y simulacion."""
    sql = """
        SELECT
            COUNT(id) AS total_pedidos,
            COUNT(CASE WHEN estado != %s THEN 1 END) AS pedidos_activos,
            COUNT(CASE WHEN estado = %s THEN 1 END) AS pedidos_cancelados,
            COALESCE(SUM(CASE WHEN estado != %s THEN importe_total ELSE 0 END), 0.00) AS facturacion_simulada,
            COALESCE(ROUND(AVG(CASE WHEN estado != %s THEN importe_total END), 2), 0.00) AS ticket_medio,
            COALESCE(SUM(CASE WHEN estado != %s THEN numero_comensales ELSE 0 END), 0) AS comensales_totales
        FROM app_pedido;
    """
    cancelado = Pedido.Estado.CANCELADO
    params = [cancelado, cancelado, cancelado, cancelado, cancelado]
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        fila = cursor.fetchone()

    return {
        "total_pedidos": fila[0] or 0,
        "pedidos_activos": fila[1] or 0,
        "pedidos_cancelados": fila[2] or 0,
        "facturacion_simulada": Decimal(str(fila[3] or "0.00")),
        "ticket_medio": Decimal(str(fila[4] or "0.00")),
        "comensales_totales": fila[5] or 0,
    }


def obtener_actividad_por_fecha(dias: int = 7) -> list[dict[str, Any]]:
    """Devuelve la serie diaria de reservas proximas para el grafico del panel."""
    hoy = timezone.localdate()
    fecha_fin = hoy + timedelta(days=dias - 1)
    sql = """
        SELECT
            fecha_reserva,
            COUNT(id) AS num_pedidos,
            COALESCE(SUM(importe_total), 0.00) AS total_dia
        FROM app_pedido
        WHERE estado != %s
          AND fecha_reserva >= %s
          AND fecha_reserva <= %s
        GROUP BY fecha_reserva
        ORDER BY fecha_reserva ASC;
    """
    with connection.cursor() as cursor:
        cursor.execute(sql, [Pedido.Estado.CANCELADO, hoy.isoformat(), fecha_fin.isoformat()])
        filas = {str(r[0]): {"num_pedidos": r[1], "total_dia": float(r[2])} for r in cursor.fetchall()}

    dias_semana = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
    serie: list[dict[str, Any]] = []
    for offset in range(dias):
        d = hoy + timedelta(days=offset)
        iso = d.isoformat()
        dato = filas.get(iso, {"num_pedidos": 0, "total_dia": 0.0})
        serie.append(
            {
                "fecha": iso,
                "etiqueta": f"{dias_semana[d.weekday()]} {d.day}",
                "num_pedidos": dato["num_pedidos"],
                "total_dia": dato["total_dia"],
            }
        )
    return serie


def buscar_pedidos_filtrados(
    busqueda: str = "",
    estado: str = "",
    fecha_desde: Optional[date] = None,
    fecha_hasta: Optional[date] = None,
    orden: str = "-creado_en",
) -> QuerySet[Pedido]:
    """Filtra pedidos dinamicamente para el panel de gestion."""
    qs = Pedido.objects.prefetch_related("lineas__producto", "extras_pedido__extra")

    termino = (busqueda or "").strip()
    if termino:
        qs = qs.filter(
            Q(codigo__icontains=termino)
            | Q(nombre_cliente__icontains=termino)
            | Q(email_contacto__icontains=termino)
            | Q(ocasion_especial__icontains=termino)
        )

    if estado:
        qs = qs.filter(estado=estado)
    if fecha_desde:
        qs = qs.filter(fecha_reserva__gte=fecha_desde)
    if fecha_hasta:
        qs = qs.filter(fecha_reserva__lte=fecha_hasta)

    ordenes_validos = {
        "-creado_en",
        "creado_en",
        "fecha_reserva",
        "-fecha_reserva",
        "-importe_total",
        "importe_total",
        "estado",
    }
    campo_orden = orden if orden in ordenes_validos else "-creado_en"
    return qs.order_by(campo_orden)
