"""Pruebas de modelo relacional SQLite, constraints, seed y consultas SQL."""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.management import call_command
from django.db import IntegrityError, connection

from app.models import Categoria, LineaPedido, Pedido, PedidoExtra, Producto
from app.repositories.analytics_repository import (
    obtener_metricas_por_estado_sql,
    obtener_resumen_por_categoria_sql,
    obtener_totales_globales_sql,
)
from app.repositories.catalog_repository import buscar_productos
from app.services.order_service import crear_pedido


@pytest.mark.django_db
def test_sqlite_foreign_keys_activas():
    """Verifica que SQLite tiene activada la integridad referencial PRAGMA foreign_keys."""
    with connection.cursor() as cursor:
        cursor.execute("PRAGMA foreign_keys;")
        valor = cursor.fetchone()[0]
    assert valor == 1


@pytest.mark.django_db
def test_check_constraints_rechaza_precio_negativo(catalogo_base):
    """Comprueba que las restricciones CHECK de SQLite impiden precios negativos."""
    with pytest.raises(IntegrityError):
        Producto.objects.create(
            categoria=catalogo_base["cat_salada"],
            nombre="Producto invalido",
            slug="producto-invalido-negativo",
            descripcion="Debe fallar en SQLite",
            precio_base=Decimal("-5.00"),
            stock_disponible=3,
        )


@pytest.mark.django_db
def test_sql_join_y_agregaciones(catalogo_base):
    """Comprueba consultas SQL explicitas con JOIN, COUNT, SUM y AVG."""
    crear_pedido(
        producto_id=catalogo_base["prod_tabla"].id,
        tamano=Pedido.Tamano.M,
        numero_comensales=5,
        cantidad_tablas=2,
        extras_ids_cantidades=[(catalogo_base["extra_miel"].id, 1)],
        fecha_reserva=catalogo_base["fecha_valida"],
        franja_horaria=Pedido.FranjaHoraria.MANANA,
        nombre_cliente="Ana Demo",
        email_contacto="ana.demo@example.com",
    )

    resumen_cat = obtener_resumen_por_categoria_sql()
    assert len(resumen_cat) == 1
    assert resumen_cat[0]["categoria_nombre"] == "Tablas Gourmet Test"
    assert resumen_cat[0]["total_pedidos"] == 1
    assert resumen_cat[0]["unidades_solicitadas"] == 2
    assert resumen_cat[0]["importe_productos"] == Decimal("80.00")
    assert resumen_cat[0]["ticket_medio_productos"] == Decimal("80.00")

    estados = obtener_metricas_por_estado_sql()
    assert any(e["estado"] == Pedido.Estado.PENDIENTE and e["cantidad"] == 1 for e in estados)

    totales = obtener_totales_globales_sql()
    assert totales["pedidos_activos"] == 1
    assert totales["comensales_totales"] == 5


@pytest.mark.django_db
def test_sql_resumen_categoria_multilinea_sin_duplicidades(catalogo_base):
    """Verifica que pedidos multilinea, multicategoria, cancelados y filtros no dupliquen importes."""
    prod_salada_2 = Producto.objects.create(
        categoria=catalogo_base["cat_salada"],
        nombre="Tabla Quesos Test 2",
        slug="tabla-quesos-test-2",
        descripcion="Segunda propuesta en la misma categoria",
        precio_base=Decimal("25.00"),
        stock_disponible=10,
        raciones_base=2,
        activo=True,
    )
    fecha_1 = catalogo_base["fecha_valida"]
    fecha_2 = fecha_1 + timedelta(days=2)

    # Pedido 1: 2 lineas de Cat Salada (80.00 + 25.00 = 105.00, 3 uds)
    #         + 1 linea de Cat Dulce (40.00, 2 uds)
    #         + ajuste y extra globales -> importe_total = 210.00
    ped_mixto = Pedido.objects.create(
        codigo="ET-SQL-MIX-01",
        nombre_cliente="Mixto Uno",
        email_contacto="mix1@example.com",
        fecha_reserva=fecha_1,
        franja_horaria=Pedido.FranjaHoraria.MANANA,
        tamano=Pedido.Tamano.L,
        numero_comensales=8,
        estado=Pedido.Estado.CONFIRMADO,
        importe_base=Decimal("145.00"),
        ajuste_tamano=Decimal("61.50"),
        importe_extras=Decimal("3.50"),
        importe_total=Decimal("210.00"),
        stock_descontado=True,
    )
    LineaPedido.objects.create(
        pedido=ped_mixto,
        producto=catalogo_base["prod_tabla"],
        cantidad=2,
        precio_unitario=Decimal("40.00"),
        subtotal=Decimal("80.00"),
    )
    LineaPedido.objects.create(
        pedido=ped_mixto,
        producto=prod_salada_2,
        cantidad=1,
        precio_unitario=Decimal("25.00"),
        subtotal=Decimal("25.00"),
    )
    LineaPedido.objects.create(
        pedido=ped_mixto,
        producto=catalogo_base["prod_dulce"],
        cantidad=2,
        precio_unitario=Decimal("20.00"),
        subtotal=Decimal("40.00"),
    )
    PedidoExtra.objects.create(
        pedido=ped_mixto,
        extra=catalogo_base["extra_miel"],
        cantidad=1,
        precio_unitario=Decimal("3.50"),
        subtotal=Decimal("3.50"),
    )

    # Pedido 2 (fecha posterior): 1 linea Cat Salada (40.00, 1 ud)
    ped_salada_2 = Pedido.objects.create(
        codigo="ET-SQL-SAL-02",
        nombre_cliente="Salada Dos",
        email_contacto="sal2@example.com",
        fecha_reserva=fecha_2,
        franja_horaria=Pedido.FranjaHoraria.TARDE,
        tamano=Pedido.Tamano.S,
        numero_comensales=2,
        estado=Pedido.Estado.PENDIENTE,
        importe_base=Decimal("40.00"),
        ajuste_tamano=Decimal("0.00"),
        importe_extras=Decimal("0.00"),
        importe_total=Decimal("40.00"),
        stock_descontado=True,
    )
    LineaPedido.objects.create(
        pedido=ped_salada_2,
        producto=catalogo_base["prod_tabla"],
        cantidad=1,
        precio_unitario=Decimal("40.00"),
        subtotal=Decimal("40.00"),
    )

    # Pedido 3: CANCELADO -> debe quedar excluido
    ped_cancelado = Pedido.objects.create(
        codigo="ET-SQL-CAN-03",
        nombre_cliente="Cancelado Tres",
        email_contacto="can3@example.com",
        fecha_reserva=fecha_1,
        franja_horaria=Pedido.FranjaHoraria.MEDIODIA,
        tamano=Pedido.Tamano.M,
        numero_comensales=4,
        estado=Pedido.Estado.CANCELADO,
        importe_base=Decimal("40.00"),
        ajuste_tamano=Decimal("14.00"),
        importe_extras=Decimal("0.00"),
        importe_total=Decimal("54.00"),
        stock_descontado=False,
    )
    LineaPedido.objects.create(
        pedido=ped_cancelado,
        producto=catalogo_base["prod_tabla"],
        cantidad=3,
        precio_unitario=Decimal("40.00"),
        subtotal=Decimal("120.00"),
    )

    resumen = {r["categoria_nombre"]: r for r in obtener_resumen_por_categoria_sql()}
    cat_salada = resumen["Tablas Gourmet Test"]
    cat_dulce = resumen["Sweet Test"]

    # Cat Salada: 2 pedidos activos (105.00 + 40.00 = 145.00), 4 uds, media por pedido = 72.50
    assert cat_salada["total_pedidos"] == 2
    assert cat_salada["unidades_solicitadas"] == 4
    assert cat_salada["importe_productos"] == Decimal("145.00")
    assert cat_salada["ticket_medio_productos"] == Decimal("72.50")

    # Cat Dulce: 1 pedido activo (solo 40.00 de su linea, nunca 210.00), 2 uds, media = 40.00
    assert cat_dulce["total_pedidos"] == 1
    assert cat_dulce["unidades_solicitadas"] == 2
    assert cat_dulce["importe_productos"] == Decimal("40.00")
    assert cat_dulce["ticket_medio_productos"] == Decimal("40.00")

    # Filtro de fecha: solo fecha_2 devuelve unicamente Pedido 2 en Cat Salada
    resumen_f2 = obtener_resumen_por_categoria_sql(fecha_desde=fecha_2, fecha_hasta=fecha_2)
    assert len(resumen_f2) == 1
    assert resumen_f2[0]["categoria_nombre"] == "Tablas Gourmet Test"
    assert resumen_f2[0]["total_pedidos"] == 1
    assert resumen_f2[0]["unidades_solicitadas"] == 1
    assert resumen_f2[0]["importe_productos"] == Decimal("40.00")


@pytest.mark.django_db
def test_busqueda_con_filtros_dinamicos_y_ordenacion(catalogo_base):
    """Comprueba filtros por categoria, texto y ordenacion segura sin SQL injection."""
    qs_cat = buscar_productos(categoria_slug="sweet-test")
    assert list(qs_cat) == [catalogo_base["prod_dulce"]]

    qs_busqueda = buscar_productos(busqueda="Ibérica")
    assert list(qs_busqueda) == [catalogo_base["prod_tabla"]]

    # Intento de inyeccion SQL en termino de busqueda: parametrizado y seguro
    qs_sqli = buscar_productos(busqueda="' OR 1=1; --")
    assert qs_sqli.count() == 0

    qs_orden = buscar_productos(orden="precio_asc")
    assert list(qs_orden) == [catalogo_base["prod_dulce"], catalogo_base["prod_tabla"]]


@pytest.mark.django_db
def test_comando_seed_demo_es_idempotente():
    """Verifica que ejecutar seed_demo dos veces no duplica categorias ni productos."""
    call_command("seed_demo")
    c1 = Categoria.objects.count()
    p1 = Producto.objects.count()
    ped1 = Pedido.objects.count()

    call_command("seed_demo")
    assert Categoria.objects.count() == c1 == 5
    assert Producto.objects.count() == p1 >= 12
    assert Pedido.objects.count() == ped1 >= 6
