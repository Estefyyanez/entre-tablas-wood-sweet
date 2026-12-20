"""Registro de modelos en el admin nativo de Django como respaldo tecnico."""

from django.contrib import admin

from app.models import (
    Categoria,
    DisponibilidadFecha,
    Extra,
    LineaPedido,
    Pedido,
    PedidoExtra,
    Producto,
)


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "slug", "orden", "activo")
    list_filter = ("activo",)
    search_fields = ("nombre", "slug")


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "categoria", "precio_base", "stock_disponible", "activo")
    list_filter = ("categoria", "activo", "es_personalizable")
    search_fields = ("nombre", "descripcion")


@admin.register(Extra)
class ExtraAdmin(admin.ModelAdmin):
    list_display = ("nombre", "tipo", "precio", "stock_disponible", "activo")
    list_filter = ("tipo", "activo")
    search_fields = ("nombre",)


@admin.register(DisponibilidadFecha)
class DisponibilidadFechaAdmin(admin.ModelAdmin):
    list_display = ("fecha", "capacidad_maxima", "bloqueado", "nota")
    list_filter = ("bloqueado",)


class LineaPedidoInline(admin.TabularInline):
    model = LineaPedido
    extra = 0


class PedidoExtraInline(admin.TabularInline):
    model = PedidoExtra
    extra = 0


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = (
        "codigo",
        "nombre_cliente",
        "fecha_reserva",
        "franja_horaria",
        "estado",
        "importe_total",
    )
    list_filter = ("estado", "tamano", "fecha_reserva")
    search_fields = ("codigo", "nombre_cliente", "email_contacto")
    inlines = [LineaPedidoInline, PedidoExtraInline]
