"""Servicio de generacion de resumen PDF de pedido con ReportLab."""

from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from django.conf import settings
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.models import Pedido

COLOR_CHOCOLATE = colors.HexColor("#3D2414")
COLOR_MADERA = colors.HexColor("#8B5A2B")
COLOR_BURDEOS = colors.HexColor("#7A1C24")
COLOR_CREMA = colors.HexColor("#FAF5ED")
COLOR_BORDE = colors.HexColor("#E2D5C3")
COLOR_OLIVA = colors.HexColor("#4D6129")


def generar_pdf_pedido(pedido: Pedido) -> bytes:
    """Genera un documento PDF maquetado y descargable con el resumen del pedido."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
        title=f"Resumen Pedido {pedido.codigo} - ENTRE TABLAS",
        author="ENTRE TABLAS | by Wood & Sweet",
    )

    estilos = getSampleStyleSheet()
    estilo_titulo = ParagraphStyle(
        "TituloMarca",
        parent=estilos["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=19,
        textColor=COLOR_CHOCOLATE,
        spaceAfter=2,
    )
    estilo_subtitulo = ParagraphStyle(
        "SubtituloMarca",
        parent=estilos["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=10,
        textColor=COLOR_MADERA,
        spaceAfter=4,
    )
    estilo_seccion = ParagraphStyle(
        "Seccion",
        parent=estilos["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        textColor=COLOR_BURDEOS,
        spaceBefore=12,
        spaceAfter=6,
    )
    estilo_normal = ParagraphStyle(
        "TextoNormal",
        parent=estilos["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13,
        textColor=COLOR_CHOCOLATE,
    )
    estilo_negrita = ParagraphStyle(
        "TextoNegrita",
        parent=estilo_normal,
        fontName="Helvetica-Bold",
    )
    estilo_aviso = ParagraphStyle(
        "AvisoDemo",
        parent=estilos["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=11.5,
        textColor=COLOR_CHOCOLATE,
    )

    estilo_pie = ParagraphStyle(
        "PieDiscreto",
        parent=estilos["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=8.0,
        leading=11,
        textColor=COLOR_MADERA,
        alignment=1,
    )

    elementos = []

    logo_path = Path(settings.BASE_DIR) / "app" / "static" / "app" / "img" / "logo_ws.png"
    celda_logo = ""
    if logo_path.exists():
        celda_logo = Image(str(logo_path), width=2.4 * cm, height=2.4 * cm)

    cabecera_texto = [
        Paragraph("ENTRE TABLAS", estilo_titulo),
        Paragraph("by Wood &amp; Sweet · Sabores y Momentos", estilo_subtitulo),
        Paragraph("<b>Resumen de solicitud de pedido</b>", estilo_normal),
        Paragraph(
            f"<b>Número de referencia:</b> {pedido.codigo} &nbsp;&nbsp;|&nbsp;&nbsp; "
            f"<b>Estado:</b> {escape(pedido.get_estado_display())}",
            estilo_normal,
        ),
    ]
    tabla_cabecera = Table(
        [[celda_logo, cabecera_texto]],
        colWidths=[2.8 * cm, 14.4 * cm],
    )
    tabla_cabecera.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BACKGROUND", (0, 0), (-1, -1), COLOR_CREMA),
                ("BOX", (0, 0), (-1, -1), 1, COLOR_BORDE),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    elementos.append(tabla_cabecera)
    elementos.append(Spacer(1, 0.4 * cm))

    elementos.append(Paragraph("Datos de la reserva y del encargo", estilo_seccion))
    datos_reserva = [
        [
            Paragraph("<b>Cliente:</b>", estilo_normal),
            Paragraph(escape(pedido.nombre_cliente), estilo_normal),
            Paragraph("<b>Fecha reserva:</b>", estilo_normal),
            Paragraph(pedido.fecha_reserva.strftime("%d/%m/%Y"), estilo_normal),
        ],
        [
            Paragraph("<b>Email contacto:</b>", estilo_normal),
            Paragraph(escape(pedido.email_contacto), estilo_normal),
            Paragraph("<b>Franja horaria:</b>", estilo_normal),
            Paragraph(escape(pedido.franja_horaria), estilo_normal),
        ],
        [
            Paragraph("<b>Tamaño tabla:</b>", estilo_normal),
            Paragraph(escape(pedido.get_tamano_display()), estilo_normal),
            Paragraph("<b>Comensales:</b>", estilo_normal),
            Paragraph(f"{pedido.numero_comensales} personas", estilo_normal),
        ],
        [
            Paragraph("<b>Ocasión:</b>", estilo_normal),
            Paragraph(escape(pedido.ocasion_especial), estilo_normal),
            Paragraph("<b>Fecha emisión:</b>", estilo_normal),
            Paragraph(pedido.creado_en.strftime("%d/%m/%Y %H:%M"), estilo_normal),
        ],
    ]
    tabla_datos = Table(
        datos_reserva,
        colWidths=[3.1 * cm, 5.5 * cm, 3.1 * cm, 5.5 * cm],
    )
    tabla_datos.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, COLOR_BORDE),
                ("BACKGROUND", (0, 0), (0, -1), COLOR_CREMA),
                ("BACKGROUND", (2, 0), (2, -1), COLOR_CREMA),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elementos.append(tabla_datos)

    elementos.append(Paragraph("Detalle de productos y complementos", estilo_seccion))
    filas_detalle = [
        [
            Paragraph("<b>Concepto</b>", estilo_negrita),
            Paragraph("<b>Tipo</b>", estilo_negrita),
            Paragraph("<b>Cant.</b>", estilo_negrita),
            Paragraph("<b>Precio ud.</b>", estilo_negrita),
            Paragraph("<b>Subtotal</b>", estilo_negrita),
        ]
    ]

    for linea in pedido.lineas.select_related("producto").all():
        filas_detalle.append(
            [
                Paragraph(escape(linea.producto.nombre), estilo_normal),
                Paragraph("Tabla / Propuesta", estilo_normal),
                Paragraph(str(linea.cantidad), estilo_normal),
                Paragraph(f"{linea.precio_unitario:.2f} EUR", estilo_normal),
                Paragraph(f"{linea.subtotal:.2f} EUR", estilo_normal),
            ]
        )

    if pedido.ajuste_tamano > 0:
        etiqueta_ajuste = (
            f"Ajuste por tamaño ({escape(pedido.get_tamano_display())}) "
            f"y {pedido.numero_comensales} comensales"
        )
        filas_detalle.append(
            [
                Paragraph(etiqueta_ajuste, estilo_normal),
                Paragraph("Personalización", estilo_normal),
                Paragraph("1", estilo_normal),
                Paragraph(f"{pedido.ajuste_tamano:.2f} EUR", estilo_normal),
                Paragraph(f"{pedido.ajuste_tamano:.2f} EUR", estilo_normal),
            ]
        )

    for pe in pedido.extras_pedido.select_related("extra").all():
        filas_detalle.append(
            [
                Paragraph(escape(pe.extra.nombre), estilo_normal),
                Paragraph(escape(pe.extra.get_tipo_display()), estilo_normal),
                Paragraph(str(pe.cantidad), estilo_normal),
                Paragraph(f"{pe.precio_unitario:.2f} EUR", estilo_normal),
                Paragraph(f"{pe.subtotal:.2f} EUR", estilo_normal),
            ]
        )

    tabla_detalle = Table(
        filas_detalle,
        colWidths=[7.0 * cm, 3.6 * cm, 1.5 * cm, 2.5 * cm, 2.6 * cm],
    )
    tabla_detalle.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), COLOR_CREMA),
                ("LINEABOVE", (0, 0), (-1, 0), 1, COLOR_MADERA),
                ("LINEBELOW", (0, 0), (-1, 0), 1, COLOR_MADERA),
                ("GRID", (0, 1), (-1, -1), 0.5, COLOR_BORDE),
                ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elementos.append(tabla_detalle)
    elementos.append(Spacer(1, 0.35 * cm))

    resumen_importes = [
        [
            Paragraph("Importe base productos:", estilo_normal),
            Paragraph(f"{pedido.importe_base:.2f} EUR", estilo_normal),
        ],
        [
            Paragraph("Ajuste tamaño y comensales:", estilo_normal),
            Paragraph(f"{pedido.ajuste_tamano:.2f} EUR", estilo_normal),
        ],
        [
            Paragraph("Extras y complementos:", estilo_normal),
            Paragraph(f"{pedido.importe_extras:.2f} EUR", estilo_normal),
        ],
        [
            Paragraph("<b>IMPORTE TOTAL ESTIMADO:</b>", estilo_negrita),
            Paragraph(f"<b>{pedido.importe_total:.2f} EUR</b>", estilo_negrita),
        ],
    ]
    tabla_totales = Table(resumen_importes, colWidths=[12.2 * cm, 5.0 * cm])
    tabla_totales.setStyle(
        TableStyle(
            [
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("LINEABOVE", (0, -1), (-1, -1), 1.2, COLOR_BURDEOS),
                ("BACKGROUND", (0, -1), (-1, -1), COLOR_CREMA),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elementos.append(tabla_totales)

    if pedido.observaciones:
        elementos.append(Paragraph("Observaciones e intolerancias indicadas", estilo_seccion))
        observaciones_seguras = escape(pedido.observaciones).replace("\n", "<br/>")
        elementos.append(Paragraph(observaciones_seguras, estilo_normal))

    elementos.append(Spacer(1, 0.55 * cm))
    agradecimiento_tabla = Table(
        [
            [
                Paragraph(
                    "<b>¡Gracias por elegir Wood &amp; Sweet!</b><br/><br/>"
                    "Hemos recibido tu solicitud y estamos deseando ayudarte a preparar algo "
                    "especial. Revisaremos los detalles y nos pondremos en contacto contigo para "
                    "confirmar la disponibilidad y las condiciones del pedido.",
                    estilo_aviso,
                )
            ]
        ],
        colWidths=[17.2 * cm],
    )
    agradecimiento_tabla.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), COLOR_CREMA),
                ("BOX", (0, 0), (-1, -1), 1, COLOR_BORDE),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
            ]
        )
    )
    elementos.append(agradecimiento_tabla)
    elementos.append(Spacer(1, 0.4 * cm))
    elementos.append(
        Paragraph(
            "Solicitud pendiente de confirmación. Este documento no acredita el pago "
            "ni constituye una factura.",
            estilo_pie,
        )
    )

    doc.build(elementos)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
