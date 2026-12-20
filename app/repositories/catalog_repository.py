"""Repositorio de catalogo (categorias, productos y extras) con filtros dinamicos."""

from typing import Optional

from django.db.models import Count, Q, QuerySet

from app.models import Categoria, Extra, Producto


def obtener_categorias_activas() -> QuerySet[Categoria]:
    """Devuelve las categorias activas ordenadas con conteo de productos activos."""
    return (
        Categoria.objects.filter(activo=True)
        .annotate(
            total_productos=Count(
                "productos",
                filter=Q(productos__activo=True),
            )
        )
        .order_by("orden", "nombre")
    )


def buscar_productos(
    categoria_slug: Optional[str] = None,
    busqueda: str = "",
    orden: str = "categoria",
    incluir_inactivos: bool = False,
) -> QuerySet[Producto]:
    """Lista productos aplicando filtros dinamicos y ordenacion segura."""
    qs = Producto.objects.select_related("categoria")
    if not incluir_inactivos:
        qs = qs.filter(activo=True, categoria__activo=True)

    if categoria_slug:
        qs = qs.filter(categoria__slug=categoria_slug)

    termino = (busqueda or "").strip()
    if termino:
        qs = qs.filter(
            Q(nombre__icontains=termino)
            | Q(descripcion__icontains=termino)
            | Q(categoria__nombre__icontains=termino)
        )

    mapa_orden = {
        "categoria": ("categoria__orden", "nombre"),
        "precio_asc": ("precio_base", "nombre"),
        "precio_desc": ("-precio_base", "nombre"),
        "nombre": ("nombre",),
        "stock": ("stock_disponible", "nombre"),
    }
    campos_orden = mapa_orden.get(orden, ("categoria__orden", "nombre"))
    return qs.order_by(*campos_orden)


def obtener_extras_activos() -> QuerySet[Extra]:
    """Devuelve los extras activos disponibles para personalizacion."""
    return Extra.objects.filter(activo=True).order_by("tipo", "nombre")
