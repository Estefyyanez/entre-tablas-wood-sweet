"""Pruebas de modelo relacional SQLite, constraints, seed y consultas SQL."""

from decimal import Decimal

import pytest
from django.core.management import call_command
from django.db import IntegrityError, connection

from app.models import Categoria, Pedido, Producto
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
    assert resumen_cat[0]["unidades_vendidas"] == 2
    assert resumen_cat[0]["importe_simulado"] > Decimal("0.00")

    estados = obtener_metricas_por_estado_sql()
    assert any(e["estado"] == Pedido.Estado.PENDIENTE and e["cantidad"] == 1 for e in estados)

    totales = obtener_totales_globales_sql()
    assert totales["pedidos_activos"] == 1
    assert totales["comensales_totales"] == 5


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
