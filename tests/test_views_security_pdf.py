"""Pruebas de vistas publicas, CRUD de gestion, seguridad, CSRF, PDF y logging."""

from pathlib import Path

import pytest
from django.conf import settings
from django.test import Client
from django.urls import reverse

from app.models import Categoria, Pedido, Producto
from app.services.order_service import crear_pedido


@pytest.mark.django_db
def test_vistas_publicas_y_404_controlado(client, catalogo_base):
    """Comprueba que todas las rutas publicas responden 200 y una inexistente devuelve 404."""
    rutas = [
        reverse("inicio"),
        reverse("catalogo"),
        reverse("personalizar"),
        reverse("reservar"),
        reverse("consultar_pedido"),
        reverse("sobre_marca"),
        reverse("contacto"),
    ]
    for url in rutas:
        resp = client.get(url)
        assert resp.status_code == 200

    resp_404 = client.get("/ruta-que-no-existe-jamon/")
    assert resp_404.status_code == 404


@pytest.mark.django_db
def test_flujo_completo_configurador_prg_y_pdf(client, catalogo_base):
    """Simula un pedido real desde el formulario publico, PRG y descarga de PDF."""
    stock_inicial = catalogo_base["prod_tabla"].stock_disponible
    payload = {
        "producto_id": catalogo_base["prod_tabla"].id,
        "tamano": Pedido.Tamano.L,
        "numero_comensales": 8,
        "cantidad_tablas": 2,
        "ocasion_especial": "Cumpleaños o aniversario",
        "fecha_reserva": catalogo_base["fecha_valida"].isoformat(),
        "franja_horaria": Pedido.FranjaHoraria.TARDE,
        "nombre_cliente": "Sofía Demo <script>alert(1)</script>",
        "email_contacto": "sofia.demo@example.com",
        "observaciones": "Sin frutos secos",
        f"extra_{catalogo_base['extra_miel'].id}": "1",
    }

    resp = client.post(reverse("personalizar"), data=payload)
    assert resp.status_code == 302
    assert "/pedido/ET-" in resp.url

    pedido = Pedido.objects.get()
    assert pedido.nombre_cliente.startswith("Sofía Demo")
    catalogo_base["prod_tabla"].refresh_from_db()
    assert catalogo_base["prod_tabla"].stock_disponible == stock_inicial - 2

    # La confirmacion muestra los datos escapados (sin ejecutar script)
    resp_conf = client.get(resp.url)
    assert resp_conf.status_code == 200
    contenido_html = resp_conf.content.decode("utf-8")
    assert "<script>alert(1)</script>" not in contenido_html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in contenido_html

    # Descarga de PDF valida
    resp_pdf = client.get(reverse("pedido_pdf", kwargs={"codigo": pedido.codigo}))
    assert resp_pdf.status_code == 200
    assert resp_pdf["Content-Type"] == "application/pdf"
    assert resp_pdf.content.startswith(b"%PDF-")
    assert len(resp_pdf.content) > 5000


@pytest.mark.django_db
def test_privacidad_pedidos_ajenos_y_consulta_por_codigo_email(client, catalogo_base):
    """Impide a un visitante sin autorizacion acceder a pedidos ajenos por URL directa."""
    pedido = crear_pedido(
        producto_id=catalogo_base["prod_tabla"].id,
        tamano=Pedido.Tamano.S,
        numero_comensales=2,
        cantidad_tablas=1,
        extras_ids_cantidades=[],
        fecha_reserva=catalogo_base["fecha_valida"],
        franja_horaria=Pedido.FranjaHoraria.MANANA,
        nombre_cliente="Cliente Privado",
        email_contacto="privado@example.com",
    )

    # Visitante nuevo sin sesion autorizada es redirigido al buscador seguro
    resp_directo = client.get(reverse("pedido_confirmacion", kwargs={"codigo": pedido.codigo}))
    assert resp_directo.status_code == 302
    assert reverse("consultar_pedido") in resp_directo.url

    resp_pdf_ajeno = client.get(reverse("pedido_pdf", kwargs={"codigo": pedido.codigo}))
    assert resp_pdf_ajeno.status_code == 302

    # Con codigo + email erroneo no autoriza
    client.post(
        reverse("consultar_pedido"),
        {"codigo": pedido.codigo, "email_contacto": "otro@example.com"},
    )
    resp_sigue_bloqueado = client.get(
        reverse("pedido_confirmacion", kwargs={"codigo": pedido.codigo})
    )
    assert resp_sigue_bloqueado.status_code == 302

    # Con codigo + email correcto autoriza en sesion
    resp_ok = client.post(
        reverse("consultar_pedido"),
        {"codigo": pedido.codigo, "email_contacto": "privado@example.com"},
    )
    assert resp_ok.status_code == 302
    assert client.get(reverse("pedido_confirmacion", kwargs={"codigo": pedido.codigo})).status_code == 200


@pytest.mark.django_db
def test_proteccion_panel_gestion_y_csrf(client, normal_user):
    """Verifica que /gestion/ exige autenticacion staff y que CSRF rechaza POST sin token."""
    resp_anon = client.get(reverse("gestion_dashboard"))
    assert resp_anon.status_code == 302
    assert reverse("gestion_login") in resp_anon.url

    client.force_login(normal_user)
    resp_no_staff = client.get(reverse("gestion_dashboard"))
    assert resp_no_staff.status_code == 302
    assert resp_no_staff.url == reverse("inicio")

    csrf_client = Client(enforce_csrf_checks=True)
    resp_sin_csrf = csrf_client.post(reverse("contacto"), {"nombre": "X"})
    assert resp_sin_csrf.status_code == 403


@pytest.mark.django_db
def test_crud_completo_productos_y_desactivacion_segura(client, staff_user, catalogo_base):
    """Prueba alta, lectura, edicion y eliminacion/desactivacion CRUD desde vistas de gestion."""
    client.force_login(staff_user)

    # Alta
    resp_crear = client.post(
        reverse("gestion_producto_crear"),
        {
            "categoria": catalogo_base["cat_salada"].id,
            "nombre": "Tabla Nueva CRUD",
            "slug": "tabla-nueva-crud",
            "descripcion": "Creada desde vista gestion",
            "precio_base": "35.50",
            "stock_disponible": 12,
            "raciones_base": 3,
            "imagen": "app/img/real_tabla_gourmet_14.jpg",
            "es_personalizable": True,
            "activo": True,
        },
    )
    assert resp_crear.status_code == 302
    nuevo_prod = Producto.objects.get(slug="tabla-nueva-crud")

    # Lectura con filtro
    resp_lista = client.get(reverse("gestion_productos"), {"q": "Nueva CRUD"})
    assert resp_lista.status_code == 200
    assert "Tabla Nueva CRUD" in resp_lista.content.decode("utf-8")

    # Edicion
    resp_editar = client.post(
        reverse("gestion_producto_editar", kwargs={"producto_id": nuevo_prod.id}),
        {
            "categoria": catalogo_base["cat_salada"].id,
            "nombre": "Tabla Editada CRUD",
            "slug": "tabla-nueva-crud",
            "descripcion": "Editada",
            "precio_base": "39.00",
            "stock_disponible": 9,
            "raciones_base": 3,
            "imagen": "app/img/real_tabla_gourmet_14.jpg",
            "es_personalizable": True,
            "activo": True,
        },
    )
    assert resp_editar.status_code == 302
    nuevo_prod.refresh_from_db()
    assert nuevo_prod.nombre == "Tabla Editada CRUD"

    # Eliminacion fisica cuando no tiene pedidos
    resp_del = client.post(
        reverse("gestion_producto_eliminar", kwargs={"producto_id": nuevo_prod.id})
    )
    assert resp_del.status_code == 302
    assert not Producto.objects.filter(pk=nuevo_prod.id).exists()

    # Desactivacion cuando si tiene pedidos asociados (integridad referencial)
    crear_pedido(
        producto_id=catalogo_base["prod_tabla"].id,
        tamano=Pedido.Tamano.S,
        numero_comensales=2,
        cantidad_tablas=1,
        extras_ids_cantidades=[],
        fecha_reserva=catalogo_base["fecha_valida"],
        franja_horaria=Pedido.FranjaHoraria.MANANA,
        nombre_cliente="Referencia FK",
        email_contacto="fk@example.com",
    )
    resp_soft = client.post(
        reverse(
            "gestion_producto_eliminar",
            kwargs={"producto_id": catalogo_base["prod_tabla"].id},
        )
    )
    assert resp_soft.status_code == 302
    catalogo_base["prod_tabla"].refresh_from_db()
    assert catalogo_base["prod_tabla"].activo is False


@pytest.mark.django_db
def test_crud_categoria_y_logging_archivo(client, staff_user, catalogo_base):
    """Prueba CRUD de categorias y verifica que logs/app.log registra eventos."""
    client.force_login(staff_user)

    resp_cat = client.post(
        reverse("gestion_categoria_crear"),
        {
            "nombre": "Cat Temporal",
            "slug": "cat-temporal",
            "descripcion": "Prueba",
            "imagen_destacada": "app/img/real_tabla_gourmet_14.jpg",
            "orden": 9,
            "activo": True,
        },
    )
    assert resp_cat.status_code == 302
    cat = Categoria.objects.get(slug="cat-temporal")

    resp_dash = client.get(reverse("gestion_dashboard"))
    assert resp_dash.status_code == 200

    client.post(reverse("gestion_categoria_eliminar", kwargs={"categoria_id": cat.id}))
    assert not Categoria.objects.filter(pk=cat.id).exists()

    # Verifica creacion de pedido y escritura en logs/app.log
    pedido = crear_pedido(
        producto_id=catalogo_base["prod_tabla"].id,
        tamano=Pedido.Tamano.S,
        numero_comensales=2,
        cantidad_tablas=1,
        extras_ids_cantidades=[],
        fecha_reserva=catalogo_base["fecha_valida"],
        franja_horaria=Pedido.FranjaHoraria.MANANA,
        nombre_cliente="Log Test",
        email_contacto="log.secreto@example.com",
    )
    log_path = Path(settings.BASE_DIR) / "logs" / "app.log"
    assert log_path.exists()
    contenido_log = log_path.read_text(encoding="utf-8")
    assert pedido.codigo in contenido_log
    assert "log.secreto@example.com" not in contenido_log


@pytest.mark.django_db
def test_apis_presupuesto_y_disponibilidad(client, catalogo_base):
    """Comprueba los endpoints JSON validados en Python para el configurador."""
    resp_pres = client.get(
        "/api/presupuesto/",
        {
            "producto_id": catalogo_base["prod_tabla"].id,
            "tamano": "M",
            "comensales": 5,
            "cantidad": 1,
            "extras": f"{catalogo_base['extra_miel'].id}:2",
        },
    )
    assert resp_pres.status_code == 200
    data = resp_pres.json()
    assert data["ok"] is True
    assert data["importe_total"] == "61.00"

    resp_disp = client.get(
        "/api/disponibilidad/",
        {"fecha": catalogo_base["fecha_valida"].isoformat()},
    )
    assert resp_disp.status_code == 200
    assert resp_disp.json()["disponible"] is True


@pytest.mark.django_db
def test_gestion_extras_disponibilidad_y_cambio_estado_web(client, staff_user, catalogo_base):
    """Comprueba CRUD de extras, reglas de fecha y cambio de estado desde la web."""
    client.force_login(staff_user)

    # Crear extra
    resp_ext = client.post(
        reverse("gestion_extra_crear"),
        {
            "nombre": "Extra Web CRUD",
            "tipo": "COMPLEMENTO",
            "descripcion": "Creado en test",
            "precio": "5.00",
            "stock_disponible": 15,
            "activo": True,
        },
    )
    assert resp_ext.status_code == 302

    # Bloquear fecha desde panel
    resp_disp = client.post(
        reverse("gestion_disponibilidad"),
        {
            "fecha": catalogo_base["fecha_valida"].isoformat(),
            "capacidad_maxima": 2,
            "bloqueado": False,
            "nota": "Cupo ajustado en test",
        },
    )
    assert resp_disp.status_code == 302

    # Crear pedido y cambiar estado a CONFIRMADO desde la vista web
    pedido = crear_pedido(
        producto_id=catalogo_base["prod_tabla"].id,
        tamano=Pedido.Tamano.S,
        numero_comensales=2,
        cantidad_tablas=1,
        extras_ids_cantidades=[],
        fecha_reserva=catalogo_base["fecha_valida"],
        franja_horaria=Pedido.FranjaHoraria.MANANA,
        nombre_cliente="Web Estado",
        email_contacto="web.estado@example.com",
    )
    resp_est = client.post(
        reverse("gestion_pedido_estado", kwargs={"pedido_id": pedido.id}),
        {"nuevo_estado": Pedido.Estado.CONFIRMADO, "observacion_interna": "OK"},
    )
    assert resp_est.status_code == 302
    pedido.refresh_from_db()
    assert pedido.estado == Pedido.Estado.CONFIRMADO
