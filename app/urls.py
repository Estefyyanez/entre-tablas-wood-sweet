"""Rutas de la aplicacion ENTRE TABLAS | by Wood & Sweet."""

from django.urls import path

from app import views

urlpatterns = [
    # Area publica
    path("", views.inicio_view, name="inicio"),
    path("propuestas/", views.catalogo_view, name="catalogo"),
    path("personalizar/", views.personalizar_view, name="personalizar"),
    path("reservar/", views.reservar_view, name="reservar"),
    path("pedido/consultar/", views.consultar_pedido_view, name="consultar_pedido"),
    path("pedido/<str:codigo>/", views.pedido_confirmacion_view, name="pedido_confirmacion"),
    path("pedido/<str:codigo>/pdf/", views.pedido_pdf_view, name="pedido_pdf"),
    path("sobre-wood-and-sweet/", views.sobre_marca_view, name="sobre_marca"),
    path("contacto/", views.contacto_view, name="contacto"),
    # APIs JSON de soporte (lectura y previsualizacion validada en Python)
    path("api/presupuesto/", views.api_presupuesto_view, name="api_presupuesto"),
    path("api/disponibilidad/", views.api_disponibilidad_view, name="api_disponibilidad"),
    # Area privada de gestion (autenticada)
    path("gestion/login/", views.gestion_login_view, name="gestion_login"),
    path("gestion/logout/", views.gestion_logout_view, name="gestion_logout"),
    path("gestion/", views.gestion_dashboard_view, name="gestion_dashboard"),
    path("gestion/pedidos/", views.gestion_pedidos_view, name="gestion_pedidos"),
    path(
        "gestion/pedidos/<int:pedido_id>/",
        views.gestion_pedido_detalle_view,
        name="gestion_pedido_detalle",
    ),
    path(
        "gestion/pedidos/<int:pedido_id>/estado/",
        views.gestion_pedido_estado_view,
        name="gestion_pedido_estado",
    ),
    path("gestion/productos/", views.gestion_productos_view, name="gestion_productos"),
    path(
        "gestion/productos/nuevo/",
        views.gestion_producto_crear_view,
        name="gestion_producto_crear",
    ),
    path(
        "gestion/productos/<int:producto_id>/editar/",
        views.gestion_producto_editar_view,
        name="gestion_producto_editar",
    ),
    path(
        "gestion/productos/<int:producto_id>/eliminar/",
        views.gestion_producto_eliminar_view,
        name="gestion_producto_eliminar",
    ),
    path("gestion/categorias/", views.gestion_categorias_view, name="gestion_categorias"),
    path(
        "gestion/categorias/nueva/",
        views.gestion_categoria_crear_view,
        name="gestion_categoria_crear",
    ),
    path(
        "gestion/categorias/<int:categoria_id>/editar/",
        views.gestion_categoria_editar_view,
        name="gestion_categoria_editar",
    ),
    path(
        "gestion/categorias/<int:categoria_id>/eliminar/",
        views.gestion_categoria_eliminar_view,
        name="gestion_categoria_eliminar",
    ),
    path("gestion/extras/", views.gestion_extras_view, name="gestion_extras"),
    path("gestion/extras/nuevo/", views.gestion_extra_crear_view, name="gestion_extra_crear"),
    path(
        "gestion/extras/<int:extra_id>/editar/",
        views.gestion_extra_editar_view,
        name="gestion_extra_editar",
    ),
    path(
        "gestion/extras/<int:extra_id>/eliminar/",
        views.gestion_extra_eliminar_view,
        name="gestion_extra_eliminar",
    ),
    path(
        "gestion/disponibilidad/",
        views.gestion_disponibilidad_view,
        name="gestion_disponibilidad",
    ),
    path(
        "gestion/disponibilidad/<int:disp_id>/eliminar/",
        views.gestion_disponibilidad_eliminar_view,
        name="gestion_disponibilidad_eliminar",
    ),
]
