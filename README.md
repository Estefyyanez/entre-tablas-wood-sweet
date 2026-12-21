# ENTRE TABLAS | by Wood & Sweet

> **Plataforma web demostrativa para personalizar tablas gourmet, consultar disponibilidad y gestionar pedidos artesanales.**  
> Proyecto Final Personal — **UF2405** (Modelo de programación web y bases de datos) y **UF2406** (Pruebas, ciclo de vida, UML y documentación).

*"Momentos que se saborean"* — Identidad digital desarrollada para **Wood & Sweet (Sabores y Momentos)**.

---

## 1. Problema que resuelve

Los negocios gastronómicos artesanales suelen recibir encargos por mensajería informal, lo que dificulta controlar cupos diarios, calcular presupuestos transparentes, gestionar stock y evitar olvidos. **ENTRE TABLAS** centraliza la experiencia en dos áreas:

- **Área pública:** Catálogo filtrable de 5 categorías, configurador paso a paso de tablas (`S / M / L`, comensales, extras, ocasión, intolerancias), calendario de disponibilidad real, cálculo de tarifas en servidor Python, confirmación con código único y descarga de **comprobante PDF** con ReportLab.
- **Área privada de gestión (`/gestion/`):** Panel autenticado con CRUD de categorías, productos, extras y fechas, transiciones controladas de estado de pedido con restauración atómica de stock, gráfico de actividad semanal e informes SQL (`JOIN`, `COUNT`, `SUM`, `AVG`).

> **Aviso de demostración:** Esta aplicación es un demostrador académico y comercial sin pasarela de pagos electrónica ni envíos comerciales reales. Los precios mostrados son tarifas orientativas de demostración.

---

## 2. Stack tecnológico

- **Backend:** Python 3.12 · Django 5.1 · SQLite 3 (`PRAGMA foreign_keys = ON`)
- **Frontend:** Django Templates · HTML5 semántico · CSS3 personalizado · JavaScript nativo accesible
- **Documentos PDF:** ReportLab + Pillow
- **Calidad y pruebas:** `pytest` · `pytest-django` · `flake8`
- **Despliegue:** Gunicorn · WhiteNoise · `python-dotenv` · preparado para Render

---

## 3. Instalación y arranque local desde cero

```powershell
# 1. Crear y activar entorno virtual
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Configurar variables de entorno locales (copiar plantilla)
Copy-Item .env.example .env

# 4. Aplicar migraciones SQLite y cargar datos de demostración
python manage.py migrate
python manage.py seed_demo

# 5. Comprobar sistema y arrancar servidor local
python manage.py check
python manage.py runserver
```

### Acceso al panel privado en entorno local de demostración
- URL del panel: `http://127.0.0.1:8000/gestion/`
- El comando `seed_demo` crea el usuario staff a partir de las variables `DEMO_ADMIN_USER`, `DEMO_ADMIN_EMAIL` y `DEMO_ADMIN_PASSWORD` definidas en tu archivo local `.env` (o puedes crear uno manualmente con `python manage.py createsuperuser`).

---

## 4. Ejecución de pruebas y comprobaciones

```powershell
# Ejecutar suite completa (22 pruebas automatizadas sobre SQLite aislado)
pytest -v

# Verificar estilo PEP 8
flake8 app config tests
```

---

## 5. Estructura del proyecto

```text
ENTRE_TABLAS/
├── manage.py
├── requirements.txt
├── pytest.ini
├── .flake8
├── .env.example
├── .gitignore
├── build.sh
├── render.yaml
├── config/                  # Configuración Django, WSGI/ASGI y logging
├── app/
│   ├── models.py            # 7 modelos SQLite con PK, FK, UNIQUE y CHECK
│   ├── forms.py             # Formularios validados y accesibles
│   ├── views.py             # Vistas públicas, APIs JSON y panel CRUD
│   ├── urls.py
│   ├── exceptions.py        # NegocioError, StockInsuficienteError, ReservaNoDisponibleError...
│   ├── services/            # pricing_service, availability_service, order_service, pdf_service
│   ├── repositories/        # catalog_repository, analytics_repository (SQL JOIN/COUNT/SUM/AVG)
│   ├── management/commands/ # seed_demo.py idempotente
│   ├── templates/app/       # Plantillas públicas, gestión y errores 404/500
│   └── static/app/          # CSS, JS, logo transparente y fotografías/vídeo reales de Wood & Sweet
├── tests/                   # 22 pruebas reales con pytest-django
├── sql/
│   ├── schema.sql           # DDL real exportado desde SQLite
│   └── consultas_evaluacion.sql
├── docs/                    # Documentación académica completa y diagramas UML / E-R
│   └── uml/                 # Fuentes .mmd/.puml y diagramas .svg
├── logs/                    # Logs locales (app.log generado automáticamente, ignorado en Git)
└── assets_originales/       # Material gráfico original cedido por Wood & Sweet
```

---

## 6. Documentación académica y diagramas

- [01. Análisis y Especificación de Requisitos (ERS)](docs/01_analisis_ERS.md)
- [02. Scrum, Product Backlog y Kanban](docs/02_scrum_product_backlog.md)
- [03. Historias de Usuario INVEST y Escenarios Gherkin](docs/03_historias_invest_gherkin.md)
- [04. Matriz de Trazabilidad de Requisitos (RTM)](docs/04_matriz_trazabilidad.md)
- [05. Modelo Relacional SQLite, DDL y Consultas SQL](docs/05_modelo_relacional_sql.md)
- [06. Arquitectura, Excepciones, Logging, Seguridad y Accesibilidad](docs/06_arquitectura.md)
- [07. Evidencias de Pruebas Automatizadas](docs/07_pruebas.md)
- [08. Manual de Usuario](docs/08_manual_usuario.md)
- [10. Preparación para GitHub y Render](docs/10_despliegue.md)
- Diagramas visuales: [`er_modelo_relacional.svg`](docs/uml/er_modelo_relacional.svg) · [`uml_casos_uso.svg`](docs/uml/uml_casos_uso.svg) · [`uml_clases.svg`](docs/uml/uml_clases.svg) · [`uml_secuencia.svg`](docs/uml/uml_secuencia.svg)

---

## 7. Despliegue en Render y limitaciones

Consulta [docs/10_despliegue.md](docs/10_despliegue.md). En el plan gratuito de Render el sistema de archivos es efímero, por lo que los pedidos y cambios realizados en vivo **no persisten entre reinicios o redespliegues**. El Build Command `bash build.sh` ejecuta `collectstatic --no-input`, `migrate --no-input` y `seed_demo` de forma idempotente, y el arranque en producción utiliza `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 1 --threads 4`. Opcionalmente, en un plan de pago con Persistent Disk basta configurar `DJANGO_SQLITE_PATH=/var/data/db.sqlite3`.

## 8. Créditos y enlaces de publicación

- **Material gráfico y audiovisual original:** Logotipos, fotografías reales de producto y vídeo cedidos por **Wood & Sweet — Sabores y Momentos** (conservando su logotipo original sin rediseño).
- **Repositorio GitHub público:** [https://github.com/Estefyyanez/entre-tablas-wood-sweet](https://github.com/Estefyyanez/entre-tablas-wood-sweet)
- **URL pública en Render:** [https://entre-tablas-wood-sweet.onrender.com](https://entre-tablas-wood-sweet.onrender.com)
