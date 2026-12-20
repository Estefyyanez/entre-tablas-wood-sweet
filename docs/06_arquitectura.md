# 06. Arquitectura del Sistema, Excepciones, Logging, Seguridad y Accesibilidad

## 1. Arquitectura modular por capas

La aplicación sigue una separación estricta de responsabilidades dentro del paquete `app/`:

- **Capa de presentación (`templates/` + `static/`):** HTML5 semántico, CSS3 personalizado (`styles.css`) y JS progresivo (`app.js`). No contiene lógica de negocio ni cálculo autoritativo.
- **Capa de controladores HTTP (`views.py` + `urls.py`):** Orquesta peticiones GET/POST, aplica el patrón Post/Redirect/Get (PRG), gestiona mensajes flash y protege rutas privadas con `@staff_required`.
- **Capa de validación de entrada (`forms.py`):** Formularios Django con validación de tipos, rangos, fechas mínimas y etiquetas accesibles.
- **Capa de servicios de dominio (`services/`):**
  - `pricing_service.py`: Fórmula de tarifas en Python (`calcular_presupuesto`).
  - `availability_service.py`: Cupos diarios y bloqueos (`consultar_disponibilidad_fecha`, `validar_disponibilidad_reserva`).
  - `order_service.py`: Transacciones ACID (`crear_pedido`, `cambiar_estado_pedido`).
  - `pdf_service.py`: Generación de comprobantes PDF con ReportLab (`generar_pdf_pedido`).
- **Capa de acceso a datos (`models.py` + `repositories/`):**
  - `catalog_repository.py`: Consultas dinámicas seguras del catálogo.
  - `analytics_repository.py`: Consultas SQL explícitas parametrizadas (`JOIN`, `COUNT`, `SUM`, `AVG`).

### Diagramas UML relacionados
- Casos de uso: [`docs/uml/uml_casos_uso.puml`](uml/uml_casos_uso.puml) · [`docs/uml/uml_casos_uso.svg`](uml/uml_casos_uso.svg)
- Clases: [`docs/uml/uml_clases.mmd`](uml/uml_clases.mmd) · [`docs/uml/uml_clases.svg`](uml/uml_clases.svg)
- Secuencia: [`docs/uml/uml_secuencia.mmd`](uml/uml_secuencia.mmd) · [`docs/uml/uml_secuencia.svg`](uml/uml_secuencia.svg)

## 2. Jerarquía de excepciones propias (`app/exceptions.py`)

```text
Exception
└── NegocioError
    ├── StockInsuficienteError
    ├── ReservaNoDisponibleError
    ├── ConfiguracionPedidoError
    └── TransicionEstadoError
```

Las vistas capturan `NegocioError` y muestran mensajes amigables vinculados al formulario o a `messages.error`, sin exponer trazas internas al usuario final.

## 3. Logging (`config/settings.py`)

- Se crea automáticamente `logs/` (`os.makedirs(LOG_DIR, exist_ok=True)`) antes de inicializar `RotatingFileHandler` hacia `logs/app.log`.
- Se emite simultáneamente por consola (`StreamHandler`) para compatibilidad con Render.
- Se registran altas de pedidos, transiciones de estado, altas/ediciones/bajas de catálogo, intentos fallidos de acceso y advertencias de stock, evitando registrar correos completos o contraseñas en los mensajes de log.

## 4. Seguridad implementada

- Consultas SQL 100% parametrizadas (ORM + marcadores `%s` en `cursor.execute`).
- Protección CSRF obligatoria en formularios POST y `Client(enforce_csrf_checks=True)` probado.
- Escape automático de plantillas Django y escape XML (`xml.sax.saxutils.escape`) en ReportLab frente a XSS.
- Panel privado `/gestion/` protegido con autenticación Django (`PBKDF2` por defecto) y comprobación `is_staff`.
- Consulta pública de pedido protegida por sesión creadora o validación conjunta de `codigo + email_contacto`.
- Credenciales de demostración y `DJANGO_SECRET_KEY` externalizadas en `.env` (excluido en `.gitignore`).

## 5. Accesibilidad (objetivo WCAG 2.1 AA)

- Enlace `Saltar al contenido principal` (`skip-link`).
- Etiquetas HTML5 semánticas (`header`, `nav`, `main`, `section`, `aside`, `footer`).
- `<label for="...">` en todos los campos, `aria-live="polite"` para avisos dinámicos y `role="alert"` para errores.
- Selector visual de productos y tamaños implementado con `<input type="radio">` reales navegables con teclado y anillo `:focus-visible` visible de 3 px.
- **Alcance de verificación:** Se han revisado contraste, navegación por teclado, estructura semántica y textos alternativos; no se afirma certificación formal WCAG externa completa.
