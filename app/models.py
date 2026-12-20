"""Modelos relacionales SQLite para ENTRE TABLAS | by Wood & Sweet."""

from decimal import Decimal

from django.db import models
from django.db.models import Q


class Categoria(models.Model):
    """Categoria gastronomica del catalogo (ej. Tablas gourmet, Brunch, Fruta)."""

    nombre = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)
    descripcion = models.TextField(blank=True)
    icono = models.CharField(max_length=40, default="tabla")
    imagen_destacada = models.CharField(
        max_length=255,
        default="app/img/producto_tabla_14.jpeg",
    )
    orden = models.PositiveIntegerField(default=0)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["orden", "nombre"]
        verbose_name = "Categoría"
        verbose_name_plural = "Categorías"

    def __str__(self) -> str:
        return self.nombre


class Producto(models.Model):
    """Propuesta gastronomica personalizable o complementaria dentro de una categoria."""

    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.PROTECT,
        related_name="productos",
    )
    nombre = models.CharField(max_length=150)
    slug = models.SlugField(max_length=160, unique=True)
    descripcion = models.TextField()
    precio_base = models.DecimalField(max_digits=8, decimal_places=2)
    stock_disponible = models.PositiveIntegerField(default=10)
    imagen = models.CharField(
        max_length=255,
        default="app/img/producto_tabla_14.jpeg",
    )
    es_personalizable = models.BooleanField(default=True)
    raciones_base = models.PositiveIntegerField(default=2)
    activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["categoria__orden", "nombre"]
        verbose_name = "Producto"
        verbose_name_plural = "Productos"
        constraints = [
            models.CheckConstraint(
                condition=Q(precio_base__gte=Decimal("0.00")),
                name="chk_producto_precio_no_negativo",
            ),
            models.CheckConstraint(
                condition=Q(stock_disponible__gte=0),
                name="chk_producto_stock_no_negativo",
            ),
            models.CheckConstraint(
                condition=Q(raciones_base__gte=1),
                name="chk_producto_raciones_positivas",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.nombre} ({self.categoria.nombre})"


class Extra(models.Model):
    """Ingrediente adicional, complemento o presentacion especial para el configurador."""

    class TipoExtra(models.TextChoices):
        INGREDIENTE = "INGREDIENTE", "Ingrediente gourmet"
        COMPLEMENTO = "COMPLEMENTO", "Complemento dulce o bebida"
        PRESENTACION = "PRESENTACION", "Detalle o presentación"

    nombre = models.CharField(max_length=120, unique=True)
    tipo = models.CharField(
        max_length=20,
        choices=TipoExtra.choices,
        default=TipoExtra.INGREDIENTE,
    )
    descripcion = models.CharField(max_length=255, blank=True)
    precio = models.DecimalField(max_digits=7, decimal_places=2)
    stock_disponible = models.PositiveIntegerField(default=25)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["tipo", "nombre"]
        verbose_name = "Extra"
        verbose_name_plural = "Extras"
        constraints = [
            models.CheckConstraint(
                condition=Q(precio__gte=Decimal("0.00")),
                name="chk_extra_precio_no_negativo",
            ),
            models.CheckConstraint(
                condition=Q(stock_disponible__gte=0),
                name="chk_extra_stock_no_negativo",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.nombre} (+{self.precio} €)"


class DisponibilidadFecha(models.Model):
    """Control de cupos maximos y bloqueos diarios para reservas."""

    fecha = models.DateField(unique=True)
    capacidad_maxima = models.PositiveIntegerField(default=6)
    bloqueado = models.BooleanField(default=False)
    nota = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["fecha"]
        verbose_name = "Disponibilidad de fecha"
        verbose_name_plural = "Disponibilidad de fechas"
        constraints = [
            models.CheckConstraint(
                condition=Q(capacidad_maxima__gte=0),
                name="chk_disponibilidad_capacidad_no_negativa",
            ),
        ]

    def __str__(self) -> str:
        estado = "Bloqueado" if self.bloqueado else f"Cupo {self.capacidad_maxima}"
        return f"{self.fecha.isoformat()} ({estado})"


class Pedido(models.Model):
    """Encargo o reserva personalizada realizada en la plataforma."""

    class Estado(models.TextChoices):
        PENDIENTE = "PENDIENTE", "Pendiente"
        CONFIRMADO = "CONFIRMADO", "Confirmado"
        EN_PREPARACION = "EN_PREPARACION", "En preparación"
        PREPARADO = "PREPARADO", "Preparado"
        ENTREGADO = "ENTREGADO", "Entregado"
        CANCELADO = "CANCELADO", "Cancelado"

    class Tamano(models.TextChoices):
        S = "S", "Pequeña (S · 1-2 pers.)"
        M = "M", "Mediana (M · 3-5 pers.)"
        L = "L", "Grande (L · 6+ pers.)"

    class FranjaHoraria(models.TextChoices):
        MANANA = "Mañana (09:30 - 12:30)", "Mañana (09:30 - 12:30)"
        MEDIODIA = "Mediodía (12:30 - 15:30)", "Mediodía (12:30 - 15:30)"
        TARDE = "Tarde (17:00 - 20:00)", "Tarde (17:00 - 20:00)"

    codigo = models.CharField(max_length=24, unique=True)
    nombre_cliente = models.CharField(max_length=120)
    email_contacto = models.EmailField(max_length=150)
    telefono_contacto = models.CharField(max_length=30, blank=True)
    fecha_reserva = models.DateField()
    franja_horaria = models.CharField(
        max_length=40,
        choices=FranjaHoraria.choices,
        default=FranjaHoraria.MANANA,
    )
    tamano = models.CharField(
        max_length=2,
        choices=Tamano.choices,
        default=Tamano.M,
    )
    numero_comensales = models.PositiveIntegerField(default=4)
    ocasion_especial = models.CharField(max_length=100, default="Reunión o detalle")
    estado = models.CharField(
        max_length=20,
        choices=Estado.choices,
        default=Estado.PENDIENTE,
    )
    importe_base = models.DecimalField(max_digits=9, decimal_places=2, default=Decimal("0.00"))
    ajuste_tamano = models.DecimalField(max_digits=9, decimal_places=2, default=Decimal("0.00"))
    importe_extras = models.DecimalField(max_digits=9, decimal_places=2, default=Decimal("0.00"))
    importe_total = models.DecimalField(max_digits=9, decimal_places=2, default=Decimal("0.00"))
    stock_descontado = models.BooleanField(default=False)
    observaciones = models.TextField(blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-creado_en"]
        verbose_name = "Pedido"
        verbose_name_plural = "Pedidos"
        constraints = [
            models.CheckConstraint(
                condition=Q(numero_comensales__gte=1) & Q(numero_comensales__lte=200),
                name="chk_pedido_comensales_validos",
            ),
            models.CheckConstraint(
                condition=Q(importe_base__gte=Decimal("0.00")),
                name="chk_pedido_importe_base_no_negativo",
            ),
            models.CheckConstraint(
                condition=Q(ajuste_tamano__gte=Decimal("0.00")),
                name="chk_pedido_ajuste_no_negativo",
            ),
            models.CheckConstraint(
                condition=Q(importe_extras__gte=Decimal("0.00")),
                name="chk_pedido_extras_no_negativo",
            ),
            models.CheckConstraint(
                condition=Q(importe_total__gte=Decimal("0.00")),
                name="chk_pedido_total_no_negativo",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.codigo} - {self.nombre_cliente} ({self.get_estado_display()})"


class LineaPedido(models.Model):
    """Detalle de productos solicitados dentro de un pedido."""

    pedido = models.ForeignKey(
        Pedido,
        on_delete=models.CASCADE,
        related_name="lineas",
    )
    producto = models.ForeignKey(
        Producto,
        on_delete=models.PROTECT,
        related_name="lineas_pedido",
    )
    cantidad = models.PositiveIntegerField(default=1)
    precio_unitario = models.DecimalField(max_digits=8, decimal_places=2)
    subtotal = models.DecimalField(max_digits=9, decimal_places=2)

    class Meta:
        verbose_name = "Línea de pedido"
        verbose_name_plural = "Líneas de pedido"
        constraints = [
            models.CheckConstraint(
                condition=Q(cantidad__gt=0),
                name="chk_linea_cantidad_positiva",
            ),
            models.CheckConstraint(
                condition=Q(precio_unitario__gte=Decimal("0.00")),
                name="chk_linea_precio_no_negativo",
            ),
            models.CheckConstraint(
                condition=Q(subtotal__gte=Decimal("0.00")),
                name="chk_linea_subtotal_no_negativo",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.cantidad}x {self.producto.nombre} ({self.pedido.codigo})"


class PedidoExtra(models.Model):
    """Extras e ingredientes adicionales asociados a un pedido."""

    pedido = models.ForeignKey(
        Pedido,
        on_delete=models.CASCADE,
        related_name="extras_pedido",
    )
    extra = models.ForeignKey(
        Extra,
        on_delete=models.PROTECT,
        related_name="usos_pedido",
    )
    cantidad = models.PositiveIntegerField(default=1)
    precio_unitario = models.DecimalField(max_digits=7, decimal_places=2)
    subtotal = models.DecimalField(max_digits=9, decimal_places=2)

    class Meta:
        verbose_name = "Extra de pedido"
        verbose_name_plural = "Extras de pedido"
        constraints = [
            models.CheckConstraint(
                condition=Q(cantidad__gt=0),
                name="chk_pedido_extra_cantidad_positiva",
            ),
            models.CheckConstraint(
                condition=Q(precio_unitario__gte=Decimal("0.00")),
                name="chk_pedido_extra_precio_no_negativo",
            ),
            models.CheckConstraint(
                condition=Q(subtotal__gte=Decimal("0.00")),
                name="chk_pedido_extra_subtotal_no_negativo",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.cantidad}x {self.extra.nombre} ({self.pedido.codigo})"
