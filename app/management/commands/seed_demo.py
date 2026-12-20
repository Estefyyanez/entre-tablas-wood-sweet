"""Comando de gestion idempotente para cargar datos ficticios de demostracion."""

import os
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from app.models import (
    Categoria,
    DisponibilidadFecha,
    Extra,
    LineaPedido,
    Pedido,
    PedidoExtra,
    Producto,
)


class Command(BaseCommand):
    """Puebla la base de datos SQLite con catalogo, extras y pedidos de demostracion."""

    help = "Carga de forma idempotente categorias, productos, extras y pedidos de demostracion."

    @transaction.atomic
    def handle(self, *args, **options) -> None:
        self.stdout.write("Iniciando carga idempotente de datos de demostracion...")

        categorias_data = [
            {
                "nombre": "Tablas gourmet e ibéricos",
                "slug": "tablas-gourmet-ibericos",
                "descripcion": (
                    "Selecciones saladas con quesos curados y cremosos, embutidos ibéricos, "
                    "uvas, frutos secos, picos artesanales y mermeladas."
                ),
                "icono": "tabla",
                "imagen_destacada": "app/img/real_tabla_gourmet_14.jpg",
                "orden": 1,
            },
            {
                "nombre": "Brunch y desayunos",
                "slug": "brunch-y-desayunos",
                "descripcion": (
                    "Cajas desayuno y brunch personalizadas con gofres, mini sándwiches, "
                    "fruta fresca, zumo natural y dedicatoria."
                ),
                "icono": "brunch",
                "imagen_destacada": "app/img/ilustrativa_brunch_caja.jpg",
                "orden": 2,
            },
            {
                "nombre": "Fruta fresca",
                "slug": "fruta-fresca",
                "descripcion": (
                    "Bandejas y torres de fruta de temporada cortada al detalle con "
                    "presentación colorida y natural."
                ),
                "icono": "fruta",
                "imagen_destacada": "app/img/real_fruta_bandeja_8.jpg",
                "orden": 3,
            },
            {
                "nombre": "Sweet y propuestas dulces",
                "slug": "sweet-propuestas-dulces",
                "descripcion": (
                    "Mini postres en vasito, brochetas dulces y acompañamientos artesanales "
                    "para endulzar cualquier mesa."
                ),
                "icono": "sweet",
                "imagen_destacada": "app/img/ilustrativa_sweet_vasitos.jpg",
                "orden": 4,
            },
            {
                "nombre": "Eventos y celebraciones",
                "slug": "eventos-y-celebraciones",
                "descripcion": (
                    "Centros espectaculares, árboles de fruta con dips y lotes grupales "
                    "para cumpleaños, reuniones y fechas señaladas."
                ),
                "icono": "evento",
                "imagen_destacada": "app/img/ilustrativa_eventos_mesa.jpg",
                "orden": 5,
            },
        ]

        categorias_map: dict[str, Categoria] = {}
        for item in categorias_data:
            cat, _ = Categoria.objects.update_or_create(
                slug=item["slug"],
                defaults={
                    "nombre": item["nombre"],
                    "descripcion": item["descripcion"],
                    "icono": item["icono"],
                    "imagen_destacada": item["imagen_destacada"],
                    "orden": item["orden"],
                    "activo": True,
                },
            )
            categorias_map[item["slug"]] = cat

        productos_data = [
            {
                "categoria": "tablas-gourmet-ibericos",
                "slug": "tabla-iberica-maestra",
                "nombre": "Tabla Gourmet Ibérica Clásica (Demo)",
                "descripcion": (
                    "Tabla artesanal con flor de chorizo ibérico, jamón, quesos curados y brie, "
                    "uvas, frutos secos, aceitunas y mermelada."
                ),
                "precio_base": Decimal("38.00"),
                "stock_disponible": 14,
                "imagen": "app/img/real_tabla_gourmet_14.jpg",
                "raciones_base": 4,
            },
            {
                "categoria": "tablas-gourmet-ibericos",
                "slug": "tabla-salada-gran-reserva",
                "nombre": "Tabla Salada & Dips Artesanales (Demo)",
                "descripcion": (
                    "Combinación equilibrada de embutidos seleccionados, queso crema central, "
                    "aceitunas verdes y negras, almendras y grissini."
                ),
                "precio_base": Decimal("42.00"),
                "stock_disponible": 10,
                "imagen": "app/img/real_tabla_salada_11.jpg",
                "raciones_base": 4,
            },
            {
                "categoria": "tablas-gourmet-ibericos",
                "slug": "tabla-individual-degustacion",
                "nombre": "Tabla Individual Degustación (Demo)",
                "descripcion": (
                    "Formato compacto ideal para regalo o detalle individual con selección de "
                    "quesos, ibéricos, fruta y frutos secos."
                ),
                "precio_base": Decimal("19.90"),
                "stock_disponible": 18,
                "imagen": "app/img/ilustrativa_hero_tabla.jpg",
                "raciones_base": 1,
            },
            {
                "categoria": "brunch-y-desayunos",
                "slug": "caja-brunch-sweets-waffle",
                "nombre": "Caja Brunch Gofres y Fruta (Demo)",
                "descripcion": (
                    "Caja artesanal con brochetas de gofre y fresa, mini bocaditos salados, "
                    "fruta fresca variada y botellita de sirope."
                ),
                "precio_base": Decimal("24.50"),
                "stock_disponible": 15,
                "imagen": "app/img/ilustrativa_brunch_caja.jpg",
                "raciones_base": 2,
            },
            {
                "categoria": "brunch-y-desayunos",
                "slug": "pack-desayunos-grupo",
                "nombre": "Pack Cajas Desayuno + Zumo Natural (Demo)",
                "descripcion": (
                    "Lote demostrativo de cajas individuales con lazo y etiqueta personalizada "
                    "acompañadas de zumo natural de naranja."
                ),
                "precio_base": Decimal("48.00"),
                "stock_disponible": 8,
                "imagen": "app/img/ilustrativa_brunch_caja.jpg",
                "raciones_base": 4,
            },
            {
                "categoria": "brunch-y-desayunos",
                "slug": "caja-brunch-al-aire-libre",
                "nombre": "Caja Brunch Completa Dulce & Salado (Demo)",
                "descripcion": (
                    "Equilibrio entre bocados salados, fruta fresca de temporada y "
                    "brochetas dulces presentadas en caja artesanal."
                ),
                "precio_base": Decimal("26.90"),
                "stock_disponible": 12,
                "imagen": "app/img/ilustrativa_brunch_caja.jpg",
                "raciones_base": 2,
            },
            {
                "categoria": "fruta-fresca",
                "slug": "bandeja-fruta-estacional",
                "nombre": "Bandeja Geométrica de Fruta Fresca (Demo)",
                "descripcion": (
                    "Fruta de temporada laminada con fresas, arándanos, uvas, manzana, melón "
                    "y cítricos en composición artística."
                ),
                "precio_base": Decimal("19.90"),
                "stock_disponible": 16,
                "imagen": "app/img/real_fruta_bandeja_8.jpg",
                "raciones_base": 3,
            },
            {
                "categoria": "fruta-fresca",
                "slug": "torre-fruta-melon-tallado",
                "nombre": "Torre de Frutas en Melón Tallado (Demo)",
                "descripcion": (
                    "Presentación en doble altura sobre base de madera con melón tallado, "
                    "frambuesas, arándanos, piña y manzana."
                ),
                "precio_base": Decimal("38.00"),
                "stock_disponible": 7,
                "imagen": "app/img/ilustrativa_fruta_torre.jpg",
                "raciones_base": 5,
            },
            {
                "categoria": "sweet-propuestas-dulces",
                "slug": "vasitos-mini-postres-oreo",
                "nombre": "Surtido Vasitos Mini Postres Oreo (Demo)",
                "descripcion": (
                    "Pack de vasitos cremosos con base de galleta crujiente, crema suave y "
                    "topping artesanal listos para servir."
                ),
                "precio_base": Decimal("16.50"),
                "stock_disponible": 20,
                "imagen": "app/img/ilustrativa_sweet_vasitos.jpg",
                "raciones_base": 4,
            },
            {
                "categoria": "sweet-propuestas-dulces",
                "slug": "vasitos-crema-melocoton",
                "nombre": "Vasitos Dulces de Melocotón y Bizcocho (Demo)",
                "descripcion": (
                    "Capas de bizcocho tierno, crema montada y melocotón en formato individual."
                ),
                "precio_base": Decimal("16.50"),
                "stock_disponible": 18,
                "imagen": "app/img/ilustrativa_sweet_vasitos.jpg",
                "raciones_base": 4,
            },
            {
                "categoria": "sweet-propuestas-dulces",
                "slug": "dueto-dulce-celebracion",
                "nombre": "Combinado Sweet Brunch & Vasitos (Demo)",
                "descripcion": (
                    "Propuesta combinada con mini postres variados y fruta fresca con "
                    "presentación especial de degustación."
                ),
                "precio_base": Decimal("29.00"),
                "stock_disponible": 11,
                "imagen": "app/img/ilustrativa_sweet_vasitos.jpg",
                "raciones_base": 4,
            },
            {
                "categoria": "eventos-y-celebraciones",
                "slug": "arbol-frutas-dips-evento",
                "nombre": "Árbol de Frutas con Dips para Eventos (Demo)",
                "descripcion": (
                    "Torre cónica de frutas variadas coronada con estrella de piña, "
                    "galletas artesanales y dips dulces."
                ),
                "precio_base": Decimal("54.00"),
                "stock_disponible": 6,
                "imagen": "app/img/ilustrativa_eventos_mesa.jpg",
                "raciones_base": 8,
            },
            {
                "categoria": "eventos-y-celebraciones",
                "slug": "centro-festivo-frutas",
                "nombre": "Centro Festivo de Fruta y Mesa Salada (Demo)",
                "descripcion": (
                    "Propuesta especial para mesas de celebración con torre central de frutas "
                    "y acompañamiento de bocados salados."
                ),
                "precio_base": Decimal("58.90"),
                "stock_disponible": 5,
                "imagen": "app/img/ilustrativa_eventos_mesa.jpg",
                "raciones_base": 8,
            },
            {
                "categoria": "eventos-y-celebraciones",
                "slug": "mesa-mixta-wood-and-sweet",
                "nombre": "Experiencia Completa Wood & Sweet (Demo)",
                "descripcion": (
                    "Combinación premium de tabla salada familiar, fruta fresca "
                    "y surtido dulce para celebraciones."
                ),
                "precio_base": Decimal("72.00"),
                "stock_disponible": 5,
                "imagen": "app/img/real_tabla_salada_11.jpg",
                "raciones_base": 10,
            },
        ]

        productos_map: dict[str, Producto] = {}
        for item in productos_data:
            prod, _ = Producto.objects.update_or_create(
                slug=item["slug"],
                defaults={
                    "categoria": categorias_map[item["categoria"]],
                    "nombre": item["nombre"],
                    "descripcion": item["descripcion"],
                    "precio_base": item["precio_base"],
                    "stock_disponible": item["stock_disponible"],
                    "imagen": item["imagen"],
                    "es_personalizable": True,
                    "raciones_base": item["raciones_base"],
                    "activo": True,
                },
            )
            productos_map[item["slug"]] = prod

        extras_data = [
            {
                "nombre": "Selección extra de quesos curados",
                "tipo": Extra.TipoExtra.INGREDIENTE,
                "descripcion": "Cuñas adicionales de queso curado y semicurado.",
                "precio": Decimal("6.50"),
                "stock_disponible": 40,
            },
            {
                "nombre": "Aceitunas aliñadas y frutos secos",
                "tipo": Extra.TipoExtra.INGREDIENTE,
                "descripcion": "Almendras tostadas, nueces y aceitunas gourmet.",
                "precio": Decimal("4.50"),
                "stock_disponible": 45,
            },
            {
                "nombre": "Miel artesanal con romero y mermelada",
                "tipo": Extra.TipoExtra.INGREDIENTE,
                "descripcion": "Dos tarritos degustación para maridar quesos.",
                "precio": Decimal("3.80"),
                "stock_disponible": 50,
            },
            {
                "nombre": "Pack 4 vasitos mini postres",
                "tipo": Extra.TipoExtra.COMPLEMENTO,
                "descripcion": "Vasitos variados de Oreo y melocotón.",
                "precio": Decimal("9.50"),
                "stock_disponible": 30,
            },
            {
                "nombre": "Pack 4 zumos naturales de naranja",
                "tipo": Extra.TipoExtra.COMPLEMENTO,
                "descripcion": "Vasos individuales sellados para brunch.",
                "precio": Decimal("8.00"),
                "stock_disponible": 35,
            },
            {
                "nombre": "Brochetitas de gofre y fruta (4 uds)",
                "tipo": Extra.TipoExtra.COMPLEMENTO,
                "descripcion": "Gofre tierno alternado con fresa y plátano.",
                "precio": Decimal("8.50"),
                "stock_disponible": 28,
            },
            {
                "nombre": "Dips dulces de chocolate y caramelo",
                "tipo": Extra.TipoExtra.COMPLEMENTO,
                "descripcion": "Cuencos para acompañar fruta fresca.",
                "precio": Decimal("4.20"),
                "stock_disponible": 35,
            },
            {
                "nombre": "Poema y dedicatoria personalizada W&S",
                "tipo": Extra.TipoExtra.PRESENTACION,
                "descripcion": "Tarjetón impreso con mensaje a medida.",
                "precio": Decimal("2.50"),
                "stock_disponible": 80,
            },
            {
                "nombre": "Caja regalo artesanal con cuerda y sello",
                "tipo": Extra.TipoExtra.PRESENTACION,
                "descripcion": "Presentación especial con etiqueta Wood & Sweet.",
                "precio": Decimal("3.50"),
                "stock_disponible": 60,
            },
        ]

        extras_map: dict[str, Extra] = {}
        for item in extras_data:
            ext, _ = Extra.objects.update_or_create(
                nombre=item["nombre"],
                defaults={
                    "tipo": item["tipo"],
                    "descripcion": item["descripcion"],
                    "precio": item["precio"],
                    "stock_disponible": item["stock_disponible"],
                    "activo": True,
                },
            )
            extras_map[item["nombre"]] = ext

        hoy = timezone.localdate()
        DisponibilidadFecha.objects.update_or_create(
            fecha=hoy + timedelta(days=5),
            defaults={
                "capacidad_maxima": 0,
                "bloqueado": True,
                "nota": "Jornada cerrada por descanso semanal (Demo)",
            },
        )
        DisponibilidadFecha.objects.update_or_create(
            fecha=hoy + timedelta(days=2),
            defaults={
                "capacidad_maxima": 4,
                "bloqueado": False,
                "nota": "Cupo reducido por evento concertado (Demo)",
            },
        )

        # Pedidos ficticios de demostracion (sin datos personales reales)
        pedidos_demo = [
            {
                "codigo": "ET-DEMO-0001",
                "nombre_cliente": "Lucía Demo Martín",
                "email_contacto": "lucia.demo@example.com",
                "fecha_reserva": hoy + timedelta(days=2),
                "franja_horaria": Pedido.FranjaHoraria.MANANA,
                "tamano": Pedido.Tamano.M,
                "numero_comensales": 5,
                "ocasion_especial": "Cumpleaños o aniversario",
                "estado": Pedido.Estado.CONFIRMADO,
                "producto_slug": "tabla-iberica-maestra",
                "cantidad": 1,
                "extra_nombres": [
                    "Selección extra de quesos curados",
                    "Poema y dedicatoria personalizada W&S",
                ],
                "observaciones": "Pedido de demostración sin nueces.",
            },
            {
                "codigo": "ET-DEMO-0002",
                "nombre_cliente": "Carlos Prueba Navarro",
                "email_contacto": "carlos.prueba@example.com",
                "fecha_reserva": hoy + timedelta(days=3),
                "franja_horaria": Pedido.FranjaHoraria.MANANA,
                "tamano": Pedido.Tamano.S,
                "numero_comensales": 2,
                "ocasion_especial": "Brunch o desayuno especial",
                "estado": Pedido.Estado.PENDIENTE,
                "producto_slug": "caja-brunch-sweets-waffle",
                "cantidad": 2,
                "extra_nombres": ["Pack 4 zumos naturales de naranja"],
                "observaciones": "Dedicatoria de ejemplo: Feliz mañana.",
            },
            {
                "codigo": "ET-DEMO-0003",
                "nombre_cliente": "Marta Ejemplo Ruiz",
                "email_contacto": "marta.ejemplo@example.com",
                "fecha_reserva": hoy + timedelta(days=4),
                "franja_horaria": Pedido.FranjaHoraria.MEDIODIA,
                "tamano": Pedido.Tamano.L,
                "numero_comensales": 10,
                "ocasion_especial": "Evento corporativo o celebración",
                "estado": Pedido.Estado.EN_PREPARACION,
                "producto_slug": "arbol-frutas-dips-evento",
                "cantidad": 1,
                "extra_nombres": ["Dips dulces de chocolate y caramelo", "Pack 4 vasitos mini postres"],
                "observaciones": "Presentación para mesa central (demo).",
            },
            {
                "codigo": "ET-DEMO-0004",
                "nombre_cliente": "Javier Muestra Gómez",
                "email_contacto": "javier.muestra@example.com",
                "fecha_reserva": hoy + timedelta(days=1),
                "franja_horaria": Pedido.FranjaHoraria.TARDE,
                "tamano": Pedido.Tamano.M,
                "numero_comensales": 4,
                "ocasion_especial": "Reunión familiar o amigos",
                "estado": Pedido.Estado.PREPARADO,
                "producto_slug": "tabla-salada-gran-reserva",
                "cantidad": 1,
                "extra_nombres": ["Miel artesanal con romero y mermelada"],
                "observaciones": "Sin observaciones especiales.",
            },
            {
                "codigo": "ET-DEMO-0005",
                "nombre_cliente": "Elena Ficticia Serrano",
                "email_contacto": "elena.ficticia@example.com",
                "fecha_reserva": hoy - timedelta(days=1),
                "franja_horaria": Pedido.FranjaHoraria.TARDE,
                "tamano": Pedido.Tamano.M,
                "numero_comensales": 4,
                "ocasion_especial": "Regalo personalizado",
                "estado": Pedido.Estado.ENTREGADO,
                "producto_slug": "vasitos-mini-postres-oreo",
                "cantidad": 2,
                "extra_nombres": ["Caja regalo artesanal con cuerda y sello"],
                "observaciones": "Entrega simulada completada.",
            },
            {
                "codigo": "ET-DEMO-0006",
                "nombre_cliente": "Pablo Simulado Vega",
                "email_contacto": "pablo.simulado@example.com",
                "fecha_reserva": hoy + timedelta(days=6),
                "franja_horaria": Pedido.FranjaHoraria.MEDIODIA,
                "tamano": Pedido.Tamano.S,
                "numero_comensales": 3,
                "ocasion_especial": "Reunión familiar o amigos",
                "estado": Pedido.Estado.CANCELADO,
                "producto_slug": "bandeja-fruta-estacional",
                "cantidad": 1,
                "extra_nombres": [],
                "observaciones": "Cancelación de ejemplo para mostrar trazabilidad.",
            },
        ]

        for p_info in pedidos_demo:
            if Pedido.objects.filter(codigo=p_info["codigo"]).exists():
                continue
            prod = productos_map[p_info["producto_slug"]]
            extras_objs = [extras_map[n] for n in p_info["extra_nombres"]]
            importe_base = (prod.precio_base * p_info["cantidad"]).quantize(Decimal("0.01"))
            factor = {
                Pedido.Tamano.S: Decimal("1.00"),
                Pedido.Tamano.M: Decimal("1.35"),
                Pedido.Tamano.L: Decimal("1.75"),
            }[p_info["tamano"]]
            ajuste = (importe_base * (factor - Decimal("1.00"))).quantize(Decimal("0.01"))
            importe_extras = sum((e.precio for e in extras_objs), Decimal("0.00")).quantize(
                Decimal("0.01")
            )
            total = (importe_base + ajuste + importe_extras).quantize(Decimal("0.01"))
            pedido = Pedido.objects.create(
                codigo=p_info["codigo"],
                nombre_cliente=p_info["nombre_cliente"],
                email_contacto=p_info["email_contacto"],
                fecha_reserva=p_info["fecha_reserva"],
                franja_horaria=p_info["franja_horaria"],
                tamano=p_info["tamano"],
                numero_comensales=p_info["numero_comensales"],
                ocasion_especial=p_info["ocasion_especial"],
                estado=p_info["estado"],
                importe_base=importe_base,
                ajuste_tamano=ajuste,
                importe_extras=importe_extras,
                importe_total=total,
                stock_descontado=(p_info["estado"] != Pedido.Estado.CANCELADO),
                observaciones=p_info["observaciones"],
            )
            LineaPedido.objects.create(
                pedido=pedido,
                producto=prod,
                cantidad=p_info["cantidad"],
                precio_unitario=prod.precio_base,
                subtotal=importe_base,
            )
            for ext in extras_objs:
                PedidoExtra.objects.create(
                    pedido=pedido,
                    extra=ext,
                    cantidad=1,
                    precio_unitario=ext.precio,
                    subtotal=ext.precio,
                )

        # Usuario administrativo de demostracion leido desde variables de entorno
        admin_user = os.getenv("DEMO_ADMIN_USER", "").strip()
        admin_email = os.getenv("DEMO_ADMIN_EMAIL", "admin.demo@entretablas.example").strip()
        admin_pass = os.getenv("DEMO_ADMIN_PASSWORD", "").strip()

        if admin_user and admin_pass:
            User = get_user_model()
            user, created = User.objects.get_or_create(
                username=admin_user,
                defaults={
                    "email": admin_email,
                    "is_staff": True,
                    "is_superuser": True,
                },
            )
            cambios = []
            if user.email != admin_email:
                user.email = admin_email
                cambios.append("email")
            if not user.is_staff:
                user.is_staff = True
                cambios.append("is_staff")
            if not user.is_superuser:
                user.is_superuser = True
                cambios.append("is_superuser")
            if created or not user.check_password(admin_pass):
                user.set_password(admin_pass)
                cambios.append("password")
            if cambios:
                user.save()
                self.stdout.write(
                    f"Usuario de gestion '{admin_user}' inicializado/actualizado desde entorno."
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Seed completado: {Categoria.objects.count()} categorias, "
                f"{Producto.objects.count()} productos, {Extra.objects.count()} extras, "
                f"{Pedido.objects.count()} pedidos."
            )
        )
