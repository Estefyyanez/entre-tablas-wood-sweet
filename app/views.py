"""Vistas publicas y privadas de ENTRE TABLAS | by Wood & Sweet."""

import logging
from datetime import date, timedelta
from functools import wraps
from urllib.parse import quote

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import ProtectedError, Sum
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from app.exceptions import NegocioError
from app.forms import (
    CambioEstadoPedidoForm,
    CategoriaForm,
    ConsultarPedidoForm,
    ContactoForm,
    DisponibilidadFechaForm,
    ExtraForm,
    PersonalizadorPedidoForm,
    ProductoForm,
)
from app.models import Categoria, DisponibilidadFecha, Extra, Pedido, Producto
from app.repositories.analytics_repository import (
    buscar_pedidos_filtrados,
    obtener_actividad_por_fecha,
    obtener_metricas_por_estado_sql,
    obtener_resumen_por_categoria_sql,
    obtener_totales_globales_sql,
)
from app.repositories.catalog_repository import (
    buscar_productos,
    obtener_categorias_activas,
    obtener_extras_activos,
)
from app.services.availability_service import (
    consultar_disponibilidad_fecha,
    obtener_calendario_mes,
    obtener_fecha_minima_reserva,
)
from app.services.order_service import (
    TRANSICIONES_PERMITIDAS,
    cambiar_estado_pedido,
    crear_pedido,
)
from app.services.pdf_service import generar_pdf_pedido
from app.services.pricing_service import (
    COMENSALES_INCLUIDOS_TAMANO,
    FACTORES_TAMANO,
    SUPLEMENTO_COMENSAL_EXTRA,
    calcular_presupuesto,
)

logger = logging.getLogger("entre_tablas")

MESES_ES = [
    "",
    "Enero",
    "Febrero",
    "Marzo",
    "Abril",
    "Mayo",
    "Junio",
    "Julio",
    "Agosto",
    "Septiembre",
    "Octubre",
    "Noviembre",
    "Diciembre",
]


def staff_required(view_func):
    """Restringe el acceso a usuarios autenticados con rol staff."""

    @login_required
    @wraps(view_func)
    def _wrapped(request: HttpRequest, *args, **kwargs):
        if not request.user.is_staff:
            messages.error(
                request,
                "Tu cuenta no tiene permisos de gestión para acceder a este panel.",
            )
            return redirect("inicio")
        return view_func(request, *args, **kwargs)

    return _wrapped


def _autorizar_pedido_en_sesion(request: HttpRequest, codigo: str) -> None:
    codigos = request.session.get("pedidos_autorizados", [])
    if codigo not in codigos:
        codigos.append(codigo)
        request.session["pedidos_autorizados"] = codigos


def _puede_ver_pedido(request: HttpRequest, pedido: Pedido) -> bool:
    if request.user.is_authenticated and request.user.is_staff:
        return True
    codigos = request.session.get("pedidos_autorizados", [])
    return pedido.codigo in codigos


# ---------------------------------------------------------------------------
# AREA PUBLICA
# ---------------------------------------------------------------------------


@require_GET
def inicio_view(request: HttpRequest) -> HttpResponse:
    """Pagina principal boutique de ENTRE TABLAS | by Wood & Sweet."""
    categorias = obtener_categorias_activas()
    destacados = buscar_productos()[:4]
    extras_muestra = obtener_extras_activos()[:4]
    hoy = timezone.localdate()
    semanas_preview = obtener_calendario_mes(hoy.year, hoy.month)
    totales = obtener_totales_globales_sql()
    stock_total = (
        Producto.objects.filter(activo=True).aggregate(total=Sum("stock_disponible"))["total"] or 0
    )

    context = {
        "categorias": categorias,
        "destacados": destacados,
        "extras_muestra": extras_muestra,
        "mes_actual_nombre": f"{MESES_ES[hoy.month]} {hoy.year}",
        "semanas_preview": semanas_preview,
        "fecha_minima": obtener_fecha_minima_reserva(),
        "kpi_preview": {
            "pedidos": totales["pedidos_activos"],
            "stock": stock_total,
        },
    }
    return render(request, "app/public/inicio.html", context)


@require_GET
def catalogo_view(request: HttpRequest) -> HttpResponse:
    """Catalogo filtrable de propuestas gastronomicas."""
    categoria_slug = request.GET.get("categoria", "").strip()
    busqueda = request.GET.get("q", "").strip()
    orden = request.GET.get("orden", "categoria").strip()

    categorias = obtener_categorias_activas()
    productos = buscar_productos(
        categoria_slug=categoria_slug or None,
        busqueda=busqueda,
        orden=orden,
    )

    return render(
        request,
        "app/public/catalogo.html",
        {
            "categorias": categorias,
            "productos": productos,
            "categoria_actual": categoria_slug,
            "busqueda": busqueda,
            "orden_actual": orden,
        },
    )


def personalizar_view(request: HttpRequest) -> HttpResponse:
    """Configurador guiado por pasos de tablas gourmet y solicitud de reserva."""
    productos = buscar_productos().filter(stock_disponible__gt=0)
    extras = obtener_extras_activos()

    fecha_minima = obtener_fecha_minima_reserva()
    fecha_pre = request.GET.get("fecha", "").strip()
    producto_pre = request.GET.get("producto", "").strip()

    extras_cantidades_inicial: dict[int, int] = {}

    if request.method == "POST":
        form = PersonalizadorPedidoForm(request.POST)
        for extra in extras:
            raw_qty = request.POST.get(f"extra_{extra.id}", "0").strip()
            try:
                qty = int(raw_qty) if raw_qty else 0
            except ValueError:
                qty = -1
            if qty > 0:
                extras_cantidades_inicial[extra.id] = qty
            elif qty < 0:
                form.add_error(None, f"Cantidad no válida para el complemento '{extra.nombre}'.")

        if form.is_valid():
            cd = form.cleaned_data
            try:
                pedido = crear_pedido(
                    producto_id=cd["producto_id"],
                    tamano=cd["tamano"],
                    numero_comensales=cd["numero_comensales"],
                    cantidad_tablas=cd["cantidad_tablas"],
                    extras_ids_cantidades=list(extras_cantidades_inicial.items()),
                    fecha_reserva=cd["fecha_reserva"],
                    franja_horaria=cd["franja_horaria"],
                    nombre_cliente=cd["nombre_cliente"],
                    email_contacto=cd["email_contacto"],
                    telefono_contacto=cd.get("telefono_contacto", ""),
                    ocasion_especial=cd["ocasion_especial"],
                    observaciones=cd.get("observaciones", ""),
                )
                _autorizar_pedido_en_sesion(request, pedido.codigo)
                messages.success(
                    request,
                    f"¡Gracias por elegir Wood & Sweet! Tu solicitud {pedido.codigo} "
                    "ha quedado registrada. Ya puedes descargar tu resumen en PDF.",
                )
                return redirect("pedido_confirmacion", codigo=pedido.codigo)
            except NegocioError as exc:
                form.add_error(None, exc.mensaje)
                messages.error(request, exc.mensaje)
            except Exception:
                logger.exception("Error inesperado al procesar solicitud en configurador")
                form.add_error(
                    None,
                    "Ha ocurrido un problema interno al guardar la solicitud. Inténtalo de nuevo.",
                )
                messages.error(
                    request,
                    "No se pudo completar la solicitud. Revisa los datos e inténtalo nuevamente.",
                )
    else:
        initial: dict = {
            "tamano": Pedido.Tamano.M,
            "numero_comensales": 4,
            "cantidad_tablas": 1,
            "fecha_reserva": fecha_minima + timedelta(days=1),
        }
        if producto_pre.isdigit() and productos.filter(pk=int(producto_pre)).exists():
            initial["producto_id"] = int(producto_pre)
        elif productos.exists():
            initial["producto_id"] = productos.first().id

        if fecha_pre:
            try:
                fecha_parseada = date.fromisoformat(fecha_pre)
                if fecha_parseada >= fecha_minima:
                    initial["fecha_reserva"] = fecha_parseada
            except ValueError:
                pass
        form = PersonalizadorPedidoForm(initial=initial)

    selected_prod_id = form["producto_id"].value()
    try:
        selected_prod_id_int = int(selected_prod_id) if selected_prod_id else None
    except (TypeError, ValueError):
        selected_prod_id_int = None

    return render(
        request,
        "app/public/personalizar.html",
        {
            "form": form,
            "productos": productos,
            "extras": extras,
            "selected_prod_id": selected_prod_id_int,
            "extras_seleccionados": extras_cantidades_inicial,
            "fecha_minima": fecha_minima.isoformat(),
            "factores_tamano": {k: str(v) for k, v in FACTORES_TAMANO.items()},
            "comensales_incluidos": COMENSALES_INCLUIDOS_TAMANO,
            "suplemento_comensal": str(SUPLEMENTO_COMENSAL_EXTRA),
        },
    )


@require_GET
def reservar_view(request: HttpRequest) -> HttpResponse:
    """Calendario interactivo de disponibilidad de fechas y franjas horarias."""
    hoy = timezone.localdate()
    try:
        anio = int(request.GET.get("anio", hoy.year))
        mes = int(request.GET.get("mes", hoy.month))
        if mes < 1 or mes > 12 or anio < 2024 or anio > 2035:
            raise ValueError
    except ValueError:
        anio, mes = hoy.year, hoy.month

    semanas = obtener_calendario_mes(anio, mes)

    mes_ant = mes - 1 if mes > 1 else 12
    anio_ant = anio if mes > 1 else anio - 1
    mes_sig = mes + 1 if mes < 12 else 1
    anio_sig = anio if mes < 12 else anio + 1

    fecha_sel_str = request.GET.get("fecha", "")
    detalle_fecha = None
    if fecha_sel_str:
        try:
            detalle_fecha = consultar_disponibilidad_fecha(date.fromisoformat(fecha_sel_str))
        except ValueError:
            detalle_fecha = None

    return render(
        request,
        "app/public/reservar.html",
        {
            "anio": anio,
            "mes": mes,
            "mes_nombre": MESES_ES[mes],
            "semanas": semanas,
            "anio_ant": anio_ant,
            "mes_ant": mes_ant,
            "anio_sig": anio_sig,
            "mes_sig": mes_sig,
            "detalle_fecha": detalle_fecha,
            "franjas": Pedido.FranjaHoraria.choices,
            "fecha_minima": obtener_fecha_minima_reserva(),
        },
    )


def consultar_pedido_view(request: HttpRequest) -> HttpResponse:
    """Permite al usuario recuperar su pedido aportando codigo y correo."""
    codigo_inicial = request.GET.get("codigo", "").strip()
    if request.method == "POST":
        form = ConsultarPedidoForm(request.POST)
        if form.is_valid():
            codigo = form.cleaned_data["codigo"].strip().upper()
            email = form.cleaned_data["email_contacto"].strip().lower()
            pedido = Pedido.objects.filter(codigo=codigo, email_contacto__iexact=email).first()
            if pedido:
                _autorizar_pedido_en_sesion(request, pedido.codigo)
                return redirect("pedido_confirmacion", codigo=pedido.codigo)
            messages.error(
                request,
                "No hemos encontrado ninguna solicitud con ese código y correo electrónico.",
            )
    else:
        form = ConsultarPedidoForm(initial={"codigo": codigo_inicial})

    return render(request, "app/public/consultar_pedido.html", {"form": form})


@require_GET
def pedido_confirmacion_view(request: HttpRequest, codigo: str) -> HttpResponse:
    """Paso 6: resumen completo del pedido confirmado y acceso al PDF."""
    pedido = get_object_or_404(
        Pedido.objects.prefetch_related("lineas__producto", "extras_pedido__extra"),
        codigo=codigo,
    )
    if not _puede_ver_pedido(request, pedido):
        messages.info(
            request,
            "Por privacidad, introduce el código y el correo electrónico del pedido para consultarlo.",
        )
        return redirect(f"/pedido/consultar/?codigo={quote(codigo)}")

    return render(request, "app/public/pedido_confirmacion.html", {"pedido": pedido})


@require_GET
def pedido_pdf_view(request: HttpRequest, codigo: str) -> HttpResponse:
    """Genera y descarga el PDF resumen del pedido con ReportLab."""
    pedido = get_object_or_404(
        Pedido.objects.prefetch_related("lineas__producto", "extras_pedido__extra"),
        codigo=codigo,
    )
    if not _puede_ver_pedido(request, pedido):
        messages.warning(
            request,
            "Valida primero el código y correo de tu solicitud para descargar el PDF.",
        )
        return redirect(f"/pedido/consultar/?codigo={quote(codigo)}")

    pdf_bytes = generar_pdf_pedido(pedido)
    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="EntreTablas_{pedido.codigo}.pdf"'
    return response


@require_GET
def sobre_marca_view(request: HttpRequest) -> HttpResponse:
    """Historia, identidad original Wood & Sweet y presentacion audiovisual."""
    return render(request, "app/public/sobre_marca.html")


def contacto_view(request: HttpRequest) -> HttpResponse:
    """Informacion de contacto y formulario de consulta validado con PRG."""
    if request.method == "POST":
        form = ContactoForm(request.POST)
        if form.is_valid():
            logger.info(
                "Consulta recibida en formulario de contacto | asunto=%s",
                form.cleaned_data["asunto"],
            )
            messages.success(
                request,
                "¡Gracias por escribirnos! Hemos recibido tu consulta y nos pondremos en "
                "contacto contigo para ayudarte a preparar tu propuesta.",
            )
            return redirect("contacto")
        messages.error(request, "Revisa los campos marcados antes de enviar el formulario.")
    else:
        form = ContactoForm()

    return render(request, "app/public/contacto.html", {"form": form})


# ---------------------------------------------------------------------------
# APIs JSON DE PREVISUALIZACION (SERVER-SIDE VALIDATED)
# ---------------------------------------------------------------------------


@require_GET
def api_presupuesto_view(request: HttpRequest) -> JsonResponse:
    """Calcula en Python la vista previa del presupuesto para el configurador."""
    try:
        producto_id = int(request.GET.get("producto_id", "0"))
        tamano = request.GET.get("tamano", Pedido.Tamano.M)
        comensales = int(request.GET.get("comensales", "4"))
        cantidad = int(request.GET.get("cantidad", "1"))
        producto = Producto.objects.get(pk=producto_id, activo=True)

        extras_raw = request.GET.get("extras", "")
        extras_list: list[tuple[Extra, int]] = []
        if extras_raw.strip():
            for par in extras_raw.split(","):
                if ":" in par:
                    eid_str, qty_str = par.split(":", 1)
                    eid, qty = int(eid_str), int(qty_str)
                    if qty > 0:
                        ext = Extra.objects.get(pk=eid, activo=True)
                        extras_list.append((ext, qty))

        detalle = calcular_presupuesto(
            producto=producto,
            tamano=tamano,
            numero_comensales=comensales,
            cantidad_tablas=cantidad,
            extras_seleccionados=extras_list,
        )
        return JsonResponse(
            {
                "ok": True,
                "importe_base": f"{detalle.importe_base:.2f}",
                "ajuste_tamano": f"{detalle.ajuste_tamano:.2f}",
                "importe_extras": f"{detalle.importe_extras:.2f}",
                "importe_total": f"{detalle.importe_total:.2f}",
                "stock_disponible": producto.stock_disponible,
            }
        )
    except (ValueError, Producto.DoesNotExist, Extra.DoesNotExist):
        return JsonResponse({"ok": False, "error": "Selección no válida."}, status=400)
    except NegocioError as exc:
        return JsonResponse({"ok": False, "error": exc.mensaje}, status=400)


@require_GET
def api_disponibilidad_view(request: HttpRequest) -> JsonResponse:
    """Devuelve en JSON el estado de disponibilidad de una fecha concreta."""
    fecha_str = request.GET.get("fecha", "").strip()
    try:
        fecha = date.fromisoformat(fecha_str)
    except ValueError:
        return JsonResponse({"ok": False, "error": "Fecha inválida."}, status=400)

    estado = consultar_disponibilidad_fecha(fecha)
    return JsonResponse(
        {
            "ok": True,
            "fecha": estado.fecha.isoformat(),
            "disponible": estado.disponible,
            "plazas_restantes": estado.plazas_restantes,
            "capacidad_maxima": estado.capacidad_maxima,
            "motivo": estado.motivo,
        }
    )


# ---------------------------------------------------------------------------
# PANEL PRIVADO DE GESTION (AUTENTICADO)
# ---------------------------------------------------------------------------


def gestion_login_view(request: HttpRequest) -> HttpResponse:
    """Acceso autenticado al panel privado de gestion."""
    if request.user.is_authenticated and request.user.is_staff:
        return redirect("gestion_dashboard")

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is not None and user.is_staff:
            login(request, user)
            logger.info("Inicio de sesion en panel de gestion | usuario=%s", user.username)
            next_url = request.POST.get("next") or request.GET.get("next")
            if next_url and next_url.startswith("/gestion"):
                return redirect(next_url)
            return redirect("gestion_dashboard")

        logger.warning("Intento fallido de login en panel de gestion | usuario=%s", username)
        messages.error(request, "Credenciales inválidas o sin permisos de gestión.")

    return render(
        request,
        "app/gestion/login.html",
        {"next": request.GET.get("next", "")},
    )


@require_POST
def gestion_logout_view(request: HttpRequest) -> HttpResponse:
    """Cierra la sesion del panel privado."""
    if request.user.is_authenticated:
        logger.info("Cierre de sesion en panel de gestion | usuario=%s", request.user.username)
    logout(request)
    messages.info(request, "Has cerrado sesión correctamente.")
    return redirect("inicio")


@staff_required
@require_GET
def gestion_dashboard_view(request: HttpRequest) -> HttpResponse:
    """Panel principal de gestion con KPIs, SQL JOIN/agregaciones y grafico."""
    totales = obtener_totales_globales_sql()
    resumen_categorias = obtener_resumen_por_categoria_sql()
    metricas_estados = obtener_metricas_por_estado_sql()
    actividad_7d = obtener_actividad_por_fecha(dias=7)
    reservas_proximas = (
        Pedido.objects.filter(fecha_reserva__gte=timezone.localdate())
        .exclude(estado=Pedido.Estado.CANCELADO)
        .order_by("fecha_reserva", "franja_horaria")[:6]
    )
    productos_bajo_stock = Producto.objects.filter(activo=True, stock_disponible__lte=6).order_by(
        "stock_disponible"
    )
    productos_activos_total = Producto.objects.filter(activo=True).count()
    stock_total_unidades = (
        Producto.objects.filter(activo=True).aggregate(total=Sum("stock_disponible"))["total"] or 0
    )

    max_pedidos_graf = max([d["num_pedidos"] for d in actividad_7d] + [1])

    return render(
        request,
        "app/gestion/dashboard.html",
        {
            "totales": totales,
            "resumen_categorias": resumen_categorias,
            "metricas_estados": metricas_estados,
            "actividad_7d": actividad_7d,
            "max_pedidos_graf": max_pedidos_graf,
            "reservas_proximas": reservas_proximas,
            "productos_bajo_stock": productos_bajo_stock,
            "productos_activos_total": productos_activos_total,
            "stock_total_unidades": stock_total_unidades,
        },
    )


@staff_required
@require_GET
def gestion_pedidos_view(request: HttpRequest) -> HttpResponse:
    """Listado filtrable y ordenable de pedidos desde el panel privado."""
    busqueda = request.GET.get("q", "").strip()
    estado = request.GET.get("estado", "").strip()
    orden = request.GET.get("orden", "-creado_en").strip()

    pedidos = buscar_pedidos_filtrados(busqueda=busqueda, estado=estado, orden=orden)
    return render(
        request,
        "app/gestion/pedidos_list.html",
        {
            "pedidos": pedidos,
            "estados": Pedido.Estado.choices,
            "busqueda": busqueda,
            "estado_actual": estado,
            "orden_actual": orden,
        },
    )


@staff_required
@require_GET
def gestion_pedido_detalle_view(request: HttpRequest, pedido_id: int) -> HttpResponse:
    """Detalle completo de pedido con opciones de transicion de estado."""
    pedido = get_object_or_404(
        Pedido.objects.prefetch_related("lineas__producto", "extras_pedido__extra"),
        pk=pedido_id,
    )
    permitidos = TRANSICIONES_PERMITIDAS.get(pedido.estado, set())
    opciones_estado = [
        (val, label) for val, label in Pedido.Estado.choices if val in permitidos
    ]
    form_estado = CambioEstadoPedidoForm()
    form_estado.fields["nuevo_estado"].choices = opciones_estado

    return render(
        request,
        "app/gestion/pedido_detalle.html",
        {
            "pedido": pedido,
            "form_estado": form_estado,
            "opciones_estado": opciones_estado,
        },
    )


@staff_required
@require_POST
def gestion_pedido_estado_view(request: HttpRequest, pedido_id: int) -> HttpResponse:
    """Actualiza el estado de un pedido aplicando transiciones y restauracion de stock."""
    form = CambioEstadoPedidoForm(request.POST)
    if form.is_valid():
        try:
            pedido = cambiar_estado_pedido(
                pedido_id=pedido_id,
                nuevo_estado=form.cleaned_data["nuevo_estado"],
                observacion_interna=form.cleaned_data.get("observacion_interna", ""),
            )
            messages.success(
                request,
                f"Estado del pedido {pedido.codigo} actualizado a '{pedido.get_estado_display()}'.",
            )
        except NegocioError as exc:
            messages.error(request, exc.mensaje)
    else:
        messages.error(request, "Estado seleccionado no válido.")

    return redirect("gestion_pedido_detalle", pedido_id=pedido_id)


# --- CRUD Productos ---


@staff_required
@require_GET
def gestion_productos_view(request: HttpRequest) -> HttpResponse:
    """Listado CRUD de productos con busqueda, categoria y ordenacion."""
    categoria_slug = request.GET.get("categoria", "").strip()
    busqueda = request.GET.get("q", "").strip()
    orden = request.GET.get("orden", "categoria").strip()

    productos = buscar_productos(
        categoria_slug=categoria_slug or None,
        busqueda=busqueda,
        orden=orden,
        incluir_inactivos=True,
    )
    categorias = Categoria.objects.order_by("orden", "nombre")

    return render(
        request,
        "app/gestion/productos_list.html",
        {
            "productos": productos,
            "categorias": categorias,
            "categoria_actual": categoria_slug,
            "busqueda": busqueda,
            "orden_actual": orden,
        },
    )


@staff_required
def gestion_producto_crear_view(request: HttpRequest) -> HttpResponse:
    """Alta de nuevo producto con Patron POST/Redirect/GET."""
    if request.method == "POST":
        form = ProductoForm(request.POST)
        if form.is_valid():
            producto = form.save()
            logger.info("Producto creado | id=%s nombre=%s", producto.id, producto.nombre)
            messages.success(request, f"Producto '{producto.nombre}' creado correctamente.")
            return redirect("gestion_productos")
        messages.error(request, "Corrige los errores del formulario.")
    else:
        form = ProductoForm()

    return render(
        request,
        "app/gestion/producto_form.html",
        {"form": form, "modo": "crear"},
    )


@staff_required
def gestion_producto_editar_view(request: HttpRequest, producto_id: int) -> HttpResponse:
    """Edicion de un producto existente."""
    producto = get_object_or_404(Producto, pk=producto_id)
    if request.method == "POST":
        form = ProductoForm(request.POST, instance=producto)
        if form.is_valid():
            producto = form.save()
            logger.info("Producto editado | id=%s nombre=%s", producto.id, producto.nombre)
            messages.success(request, f"Producto '{producto.nombre}' actualizado.")
            return redirect("gestion_productos")
        messages.error(request, "Corrige los errores del formulario.")
    else:
        form = ProductoForm(instance=producto)

    return render(
        request,
        "app/gestion/producto_form.html",
        {"form": form, "modo": "editar", "producto": producto},
    )


@staff_required
@require_POST
def gestion_producto_eliminar_view(request: HttpRequest, producto_id: int) -> HttpResponse:
    """Elimina o desactiva un producto si ya forma parte de pedidos historicos."""
    producto = get_object_or_404(Producto, pk=producto_id)
    try:
        nombre = producto.nombre
        producto.delete()
        logger.info("Producto eliminado fisicamente | id=%s", producto_id)
        messages.success(request, f"Producto '{nombre}' eliminado definitivamente.")
    except ProtectedError:
        producto.activo = False
        producto.save(update_fields=["activo"])
        logger.info("Producto desactivado por integridad referencial | id=%s", producto_id)
        messages.warning(
            request,
            f"El producto '{producto.nombre}' tiene pedidos asociados y se ha desactivado "
            "para preservar la integridad referencial.",
        )
    return redirect("gestion_productos")


# --- CRUD Categorias ---


@staff_required
@require_GET
def gestion_categorias_view(request: HttpRequest) -> HttpResponse:
    """Listado CRUD de categorias."""
    categorias = Categoria.objects.order_by("orden", "nombre")
    return render(request, "app/gestion/categorias_list.html", {"categorias": categorias})


@staff_required
def gestion_categoria_crear_view(request: HttpRequest) -> HttpResponse:
    """Alta de nueva categoria."""
    if request.method == "POST":
        form = CategoriaForm(request.POST)
        if form.is_valid():
            categoria = form.save()
            messages.success(request, f"Categoría '{categoria.nombre}' creada.")
            return redirect("gestion_categorias")
        messages.error(request, "Revisa los datos de la categoría.")
    else:
        form = CategoriaForm()
    return render(
        request,
        "app/gestion/categoria_form.html",
        {"form": form, "modo": "crear"},
    )


@staff_required
def gestion_categoria_editar_view(request: HttpRequest, categoria_id: int) -> HttpResponse:
    """Edicion de categoria."""
    categoria = get_object_or_404(Categoria, pk=categoria_id)
    if request.method == "POST":
        form = CategoriaForm(request.POST, instance=categoria)
        if form.is_valid():
            categoria = form.save()
            messages.success(request, f"Categoría '{categoria.nombre}' actualizada.")
            return redirect("gestion_categorias")
        messages.error(request, "Revisa los datos de la categoría.")
    else:
        form = CategoriaForm(instance=categoria)
    return render(
        request,
        "app/gestion/categoria_form.html",
        {"form": form, "modo": "editar", "categoria": categoria},
    )


@staff_required
@require_POST
def gestion_categoria_eliminar_view(request: HttpRequest, categoria_id: int) -> HttpResponse:
    """Elimina o desactiva categoria respetando integridad referencial."""
    categoria = get_object_or_404(Categoria, pk=categoria_id)
    try:
        nombre = categoria.nombre
        categoria.delete()
        messages.success(request, f"Categoría '{nombre}' eliminada.")
    except ProtectedError:
        categoria.activo = False
        categoria.save(update_fields=["activo"])
        messages.warning(
            request,
            f"La categoría '{categoria.nombre}' contiene productos y ha sido desactivada.",
        )
    return redirect("gestion_categorias")


# --- CRUD Extras ---


@staff_required
@require_GET
def gestion_extras_view(request: HttpRequest) -> HttpResponse:
    """Listado CRUD de extras y complementos."""
    extras = Extra.objects.order_by("tipo", "nombre")
    return render(request, "app/gestion/extras_list.html", {"extras": extras})


@staff_required
def gestion_extra_crear_view(request: HttpRequest) -> HttpResponse:
    """Alta de extra."""
    if request.method == "POST":
        form = ExtraForm(request.POST)
        if form.is_valid():
            extra = form.save()
            messages.success(request, f"Complemento '{extra.nombre}' creado.")
            return redirect("gestion_extras")
        messages.error(request, "Revisa los datos del complemento.")
    else:
        form = ExtraForm()
    return render(request, "app/gestion/extra_form.html", {"form": form, "modo": "crear"})


@staff_required
def gestion_extra_editar_view(request: HttpRequest, extra_id: int) -> HttpResponse:
    """Edicion de extra."""
    extra = get_object_or_404(Extra, pk=extra_id)
    if request.method == "POST":
        form = ExtraForm(request.POST, instance=extra)
        if form.is_valid():
            extra = form.save()
            messages.success(request, f"Complemento '{extra.nombre}' actualizado.")
            return redirect("gestion_extras")
        messages.error(request, "Revisa los datos del complemento.")
    else:
        form = ExtraForm(instance=extra)
    return render(
        request,
        "app/gestion/extra_form.html",
        {"form": form, "modo": "editar", "extra": extra},
    )


@staff_required
@require_POST
def gestion_extra_eliminar_view(request: HttpRequest, extra_id: int) -> HttpResponse:
    """Elimina o desactiva un extra si ya aparece en pedidos."""
    extra = get_object_or_404(Extra, pk=extra_id)
    try:
        nombre = extra.nombre
        extra.delete()
        messages.success(request, f"Complemento '{nombre}' eliminado.")
    except ProtectedError:
        extra.activo = False
        extra.save(update_fields=["activo"])
        messages.warning(
            request,
            f"El complemento '{extra.nombre}' tiene pedidos asociados y se ha desactivado.",
        )
    return redirect("gestion_extras")


# --- Gestion de Disponibilidad de Fechas ---


@staff_required
def gestion_disponibilidad_view(request: HttpRequest) -> HttpResponse:
    """Configuracion de cupos diarios y bloqueos de fechas."""
    if request.method == "POST":
        form = DisponibilidadFechaForm(request.POST)
        if form.is_valid():
            fecha = form.cleaned_data["fecha"]
            DisponibilidadFecha.objects.update_or_create(
                fecha=fecha,
                defaults={
                    "capacidad_maxima": form.cleaned_data["capacidad_maxima"],
                    "bloqueado": form.cleaned_data["bloqueado"],
                    "nota": form.cleaned_data["nota"],
                },
            )
            messages.success(
                request,
                f"Disponibilidad actualizada para el {fecha.strftime('%d/%m/%Y')}.",
            )
            return redirect("gestion_disponibilidad")
        messages.error(request, "Revisa los datos introducidos.")
    else:
        form = DisponibilidadFechaForm()

    reglas = DisponibilidadFecha.objects.order_by("fecha")
    return render(
        request,
        "app/gestion/disponibilidad.html",
        {"form": form, "reglas": reglas},
    )


@staff_required
@require_POST
def gestion_disponibilidad_eliminar_view(request: HttpRequest, disp_id: int) -> HttpResponse:
    """Elimina una regla personalizada de fecha (vuelve al cupo por defecto)."""
    regla = get_object_or_404(DisponibilidadFecha, pk=disp_id)
    regla.delete()
    messages.success(request, "Regla de disponibilidad eliminada.")
    return redirect("gestion_disponibilidad")


# ---------------------------------------------------------------------------
# ERRORES CONTROLADOS
# ---------------------------------------------------------------------------


def error_404_view(request: HttpRequest, exception=None) -> HttpResponse:
    """Pagina 404 personalizada y accesible."""
    return render(request, "app/errors/404.html", status=404)


def error_500_view(request: HttpRequest) -> HttpResponse:
    """Pagina 500 controlada sin exponer trazas tecnicas al usuario."""
    return render(request, "app/errors/500.html", status=500)
