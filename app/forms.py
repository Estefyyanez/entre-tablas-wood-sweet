"""Formularios Django con validacion estricta y soporte de accesibilidad WCAG."""

from decimal import Decimal

from django import forms
from django.utils.text import slugify

from app.models import Categoria, DisponibilidadFecha, Extra, Pedido, Producto
from app.services.availability_service import obtener_fecha_minima_reserva

OCASIONES_CHOICES = [
    ("Reunión familiar o amigos", "Reunión familiar o amigos"),
    ("Cumpleaños o aniversario", "Cumpleaños o aniversario"),
    ("Regalo personalizado", "Regalo personalizado"),
    ("Brunch o desayuno especial", "Brunch o desayuno especial"),
    ("Evento corporativo o celebración", "Evento corporativo o celebración"),
]


class PersonalizadorPedidoForm(forms.Form):
    """Formulario de configuracion paso a paso de tabla gourmet y reserva."""

    producto_id = forms.IntegerField(
        min_value=1,
        label="Propuesta principal",
        error_messages={"required": "Debes seleccionar una tabla o propuesta principal."},
    )
    tamano = forms.ChoiceField(
        choices=Pedido.Tamano.choices,
        initial=Pedido.Tamano.M,
        label="Tamaño de la tabla",
    )
    numero_comensales = forms.IntegerField(
        min_value=1,
        max_value=200,
        initial=4,
        label="Número de comensales",
        widget=forms.NumberInput(attrs={"min": "1", "max": "200", "class": "form-control"}),
    )
    cantidad_tablas = forms.IntegerField(
        min_value=1,
        max_value=50,
        initial=1,
        label="Cantidad de tablas",
        widget=forms.NumberInput(attrs={"min": "1", "max": "50", "class": "form-control"}),
    )
    ocasion_especial = forms.ChoiceField(
        choices=OCASIONES_CHOICES,
        initial="Reunión familiar o amigos",
        label="Ocasión especial",
        widget=forms.Select(attrs={"class": "form-control"}),
    )
    fecha_reserva = forms.DateField(
        label="Fecha de reserva",
        widget=forms.DateInput(attrs={"type": "date", "class": "form-control"}),
        error_messages={
            "required": "Selecciona una fecha válida para tu reserva.",
            "invalid": "El formato de fecha no es válido.",
        },
    )
    franja_horaria = forms.ChoiceField(
        choices=Pedido.FranjaHoraria.choices,
        initial=Pedido.FranjaHoraria.MANANA,
        label="Franja horaria",
        widget=forms.Select(attrs={"class": "form-control"}),
    )
    nombre_cliente = forms.CharField(
        min_length=2,
        max_length=120,
        label="Nombre completo o persona de contacto",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Tu nombre y apellidos",
                "autocomplete": "name",
            }
        ),
    )
    email_contacto = forms.EmailField(
        max_length=150,
        label="Correo electrónico de contacto",
        widget=forms.EmailInput(
            attrs={
                "class": "form-control",
                "placeholder": "nombre@correo.com",
                "autocomplete": "email",
            }
        ),
    )
    telefono_contacto = forms.CharField(
        required=False,
        max_length=30,
        label="Teléfono de contacto (opcional)",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Teléfono para coordinar la entrega (opcional)",
                "autocomplete": "tel",
            }
        ),
    )
    observaciones = forms.CharField(
        required=False,
        max_length=800,
        label="Observaciones, alergias o intolerancias declaradas",
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Indica posibles intolerancias, preferencias o dedicatoria...",
            }
        ),
    )

    def clean_fecha_reserva(self):
        fecha = self.cleaned_data["fecha_reserva"]
        fecha_minima = obtener_fecha_minima_reserva()
        if fecha < fecha_minima:
            raise forms.ValidationError(
                f"La fecha debe ser igual o posterior al {fecha_minima.strftime('%d/%m/%Y')}."
            )
        return fecha


class ConsultarPedidoForm(forms.Form):
    """Formulario publico seguro para localizar un pedido por codigo y correo."""

    codigo = forms.CharField(
        max_length=24,
        label="Código de pedido",
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Ej. ET-20261220-A1B2"}
        ),
    )
    email_contacto = forms.EmailField(
        max_length=150,
        label="Correo electrónico del encargo",
        widget=forms.EmailInput(
            attrs={"class": "form-control", "placeholder": "correo@ejemplo.com"}
        ),
    )


class ContactoForm(forms.Form):
    """Formulario de contacto demostrativo con validacion en servidor."""

    nombre = forms.CharField(
        min_length=2,
        max_length=100,
        label="Nombre",
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Tu nombre"}),
    )
    email = forms.EmailField(
        max_length=150,
        label="Correo electrónico",
        widget=forms.EmailInput(
            attrs={"class": "form-control", "placeholder": "tu.correo@ejemplo.com"}
        ),
    )
    asunto = forms.CharField(
        min_length=4,
        max_length=140,
        label="Asunto",
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Consulta sobre evento o tabla"}
        ),
    )
    mensaje = forms.CharField(
        min_length=10,
        max_length=1000,
        label="Mensaje",
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Cuéntanos qué celebras, para cuántas personas y qué te gustaría incluir...",
            }
        ),
    )


class CategoriaForm(forms.ModelForm):
    """Formulario CRUD de categorias en el panel de gestion."""

    class Meta:
        model = Categoria
        fields = ["nombre", "slug", "descripcion", "imagen_destacada", "orden", "activo"]
        widgets = {
            "nombre": forms.TextInput(attrs={"class": "form-control"}),
            "slug": forms.TextInput(attrs={"class": "form-control"}),
            "descripcion": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "imagen_destacada": forms.TextInput(attrs={"class": "form-control"}),
            "orden": forms.NumberInput(attrs={"class": "form-control", "min": "0"}),
            "activo": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def clean_slug(self):
        slug = self.cleaned_data.get("slug") or slugify(self.cleaned_data.get("nombre", ""))
        return slugify(slug)


class ProductoForm(forms.ModelForm):
    """Formulario CRUD de productos en el panel de gestion."""

    IMAGENES_DISPONIBLES = [
        ("app/img/real_tabla_gourmet_14.jpg", "Tabla gourmet con flor de ibérico (Foto real W&S)"),
        ("app/img/real_tabla_salada_11.jpg", "Tabla salada sobre mantel burdeos (Foto real W&S)"),
        ("app/img/real_fruta_bandeja_8.jpg", "Bandeja geométrica de fruta fresca (Foto real W&S)"),
        ("app/img/ilustrativa_hero_tabla.jpg", "Tabla artesanal de degustación (Imagen ilustrativa)"),
        ("app/img/ilustrativa_brunch_caja.jpg", "Caja Brunch con gofres y zumo (Imagen ilustrativa)"),
        ("app/img/ilustrativa_fruta_torre.jpg", "Torre de fruta fresca en melón (Imagen ilustrativa)"),
        ("app/img/ilustrativa_sweet_vasitos.jpg", "Vasitos dulces artesanales (Imagen ilustrativa)"),
        ("app/img/ilustrativa_eventos_mesa.jpg", "Mesa de celebración y fruta (Imagen ilustrativa)"),
    ]

    imagen = forms.ChoiceField(
        choices=IMAGENES_DISPONIBLES,
        label="Fotografía del catálogo",
        widget=forms.Select(attrs={"class": "form-control"}),
    )

    class Meta:
        model = Producto
        fields = [
            "categoria",
            "nombre",
            "slug",
            "descripcion",
            "precio_base",
            "stock_disponible",
            "raciones_base",
            "imagen",
            "es_personalizable",
            "activo",
        ]
        widgets = {
            "categoria": forms.Select(attrs={"class": "form-control"}),
            "nombre": forms.TextInput(attrs={"class": "form-control"}),
            "slug": forms.TextInput(attrs={"class": "form-control"}),
            "descripcion": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "precio_base": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01", "min": "0"}
            ),
            "stock_disponible": forms.NumberInput(attrs={"class": "form-control", "min": "0"}),
            "raciones_base": forms.NumberInput(attrs={"class": "form-control", "min": "1"}),
            "es_personalizable": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "activo": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def clean_precio_base(self):
        precio = self.cleaned_data["precio_base"]
        if precio < Decimal("0.00"):
            raise forms.ValidationError("El precio base no puede ser negativo.")
        return precio

    def clean_slug(self):
        slug = self.cleaned_data.get("slug") or slugify(self.cleaned_data.get("nombre", ""))
        return slugify(slug)


class ExtraForm(forms.ModelForm):
    """Formulario CRUD de extras en el panel de gestion."""

    class Meta:
        model = Extra
        fields = ["nombre", "tipo", "descripcion", "precio", "stock_disponible", "activo"]
        widgets = {
            "nombre": forms.TextInput(attrs={"class": "form-control"}),
            "tipo": forms.Select(attrs={"class": "form-control"}),
            "descripcion": forms.TextInput(attrs={"class": "form-control"}),
            "precio": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01", "min": "0"}
            ),
            "stock_disponible": forms.NumberInput(attrs={"class": "form-control", "min": "0"}),
            "activo": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class DisponibilidadFechaForm(forms.ModelForm):
    """Formulario para configurar cupos diarios y cierres en el calendario."""

    class Meta:
        model = DisponibilidadFecha
        fields = ["fecha", "capacidad_maxima", "bloqueado", "nota"]
        widgets = {
            "fecha": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "capacidad_maxima": forms.NumberInput(attrs={"class": "form-control", "min": "0"}),
            "bloqueado": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "nota": forms.TextInput(attrs={"class": "form-control"}),
        }


class CambioEstadoPedidoForm(forms.Form):
    """Formulario para cambiar el estado de un pedido desde el panel privado."""

    nuevo_estado = forms.ChoiceField(
        choices=Pedido.Estado.choices,
        label="Nuevo estado",
        widget=forms.Select(attrs={"class": "form-control"}),
    )
    observacion_interna = forms.CharField(
        required=False,
        max_length=250,
        label="Nota interna (opcional)",
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Motivo del cambio o nota"}
        ),
    )
