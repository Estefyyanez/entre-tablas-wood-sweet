"""Fixtures reutilizables para pruebas con base de datos SQLite aislada."""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from app.models import Categoria, Extra, Producto


@pytest.fixture
def staff_user(db):
    """Usuario administrador/staff de prueba."""
    User = get_user_model()
    return User.objects.create_user(
        username="staff_test",
        email="staff.test@example.com",
        password="TestStaffPass2026!",
        is_staff=True,
        is_superuser=True,
    )


@pytest.fixture
def normal_user(db):
    """Usuario autenticado sin permisos de gestion."""
    User = get_user_model()
    return User.objects.create_user(
        username="cliente_test",
        email="cliente.test@example.com",
        password="TestClientePass2026!",
        is_staff=False,
    )


@pytest.fixture
def catalogo_base(db):
    """Crea categorias, productos y extras base para pruebas aisladas."""
    cat_salada = Categoria.objects.create(
        nombre="Tablas Gourmet Test",
        slug="tablas-gourmet-test",
        descripcion="Categoría de prueba",
        orden=1,
        activo=True,
    )
    cat_dulce = Categoria.objects.create(
        nombre="Sweet Test",
        slug="sweet-test",
        descripcion="Categoría dulce de prueba",
        orden=2,
        activo=True,
    )
    prod_tabla = Producto.objects.create(
        categoria=cat_salada,
        nombre="Tabla Ibérica Test",
        slug="tabla-iberica-test",
        descripcion="Quesos curados y embutidos ibéricos",
        precio_base=Decimal("40.00"),
        stock_disponible=10,
        raciones_base=4,
        activo=True,
    )
    prod_dulce = Producto.objects.create(
        categoria=cat_dulce,
        nombre="Vasitos Oreo Test",
        slug="vasitos-oreo-test",
        descripcion="Mini postres de prueba",
        precio_base=Decimal("20.00"),
        stock_disponible=5,
        raciones_base=4,
        activo=True,
    )
    extra_miel = Extra.objects.create(
        nombre="Miel y romero test",
        tipo=Extra.TipoExtra.INGREDIENTE,
        descripcion="Tarrito artesanal",
        precio=Decimal("3.50"),
        stock_disponible=8,
        activo=True,
    )
    extra_poema = Extra.objects.create(
        nombre="Poema personalizado test",
        tipo=Extra.TipoExtra.PRESENTACION,
        descripcion="Tarjetón impreso",
        precio=Decimal("2.50"),
        stock_disponible=20,
        activo=True,
    )
    return {
        "cat_salada": cat_salada,
        "cat_dulce": cat_dulce,
        "prod_tabla": prod_tabla,
        "prod_dulce": prod_dulce,
        "extra_miel": extra_miel,
        "extra_poema": extra_poema,
        "fecha_valida": timezone.localdate() + timedelta(days=3),
    }
