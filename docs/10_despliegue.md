# 10. Preparación para GitHub y Despliegue en Render

## 1. Archivos y configuración de despliegue

- [`requirements.txt`](../requirements.txt): Incluye `Django`, `gunicorn`, `whitenoise`, `reportlab`, `Pillow`, `python-dotenv`, `pytest`, `pytest-django`, `flake8`.
- [`build.sh`](../build.sh): Instala dependencias, compila estáticos (`collectstatic --no-input`), aplica migraciones (`migrate --no-input`) y carga datos iniciales (`seed_demo`).
- [`render.yaml`](../render.yaml): Configura el servicio web Python 3.12 en plan gratuito (`free`):
  - **Build Command:** `bash build.sh` (instala dependencias de `requirements.txt`, compila estáticos con `collectstatic --no-input`, ejecuta `migrate --no-input` y carga datos iniciales de forma idempotente con `seed_demo`).
  - **Start Command:** `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 1 --threads 4`
- [`.gitignore`](../.gitignore): Excluye `.venv`, `.env`, `db.sqlite3`, `logs/`, `staticfiles/`, `__pycache__/` y `ENTRE_TABLAS_PARA_GITHUB/`.
- [`.env.example`](../.env.example): Plantilla segura sin credenciales reales.

## 2. Variables de entorno necesarias en Render

Configurar en el panel de **Environment** de Render (nunca en GitHub):

| Variable | Uso en producción |
| :--- | :--- |
| `PYTHON_VERSION` | `3.12.10` |
| `DJANGO_DEBUG` | `False` |
| `DJANGO_SECRET_KEY` | Clave aleatoria generada por Render (`generateValue: true`) |
| `DJANGO_ALLOWED_HOSTS` | `.onrender.com,localhost,127.0.0.1` (o dominio exacto asignado) |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://*.onrender.com` (o `https://<tu-app>.onrender.com`) |
| `DJANGO_SECURE_SSL_REDIRECT` | `True` |
| `DEMO_ADMIN_USER` | Usuario administrador para `/gestion/login/` |
| `DEMO_ADMIN_EMAIL` | Correo de la cuenta administrativa de demostración |
| `DEMO_ADMIN_PASSWORD` | Contraseña segura para el panel de gestión |
| `ENTRE_TABLAS_MAX_PEDIDOS_DIA` | Cupo diario por defecto (ej. `6`) |
| `ENTRE_TABLAS_MIN_ANTELACION_DIAS` | Días mínimos de antelación (ej. `1`) |
| `DJANGO_SQLITE_PATH` | *(Opcional)* Ruta al archivo SQLite (por defecto `db.sqlite3` en la raíz del proyecto) |

## 3. Comportamiento de SQLite en Render (Plan Gratuito vs Disco Persistente)

### Solución académica reproducible en Plan Gratuito (`free`)
1. El plan gratuito de Render utiliza **sistema de archivos efímero** y suspende el servicio tras inactividad.
2. Durante el despliegue, el Build Command `bash build.sh` ejecuta de forma reproducible e idempotente:
   - `python manage.py collectstatic --no-input`
   - `python manage.py migrate --no-input`
   - `python manage.py seed_demo`
3. **Tras cada despliegue:** SQLite queda inicializada con todas las tablas, 5 categorías, 14 productos, 9 extras, pedidos de muestra y el usuario administrador definido en `DEMO_ADMIN_USER` / `DEMO_ADMIN_PASSWORD`.
4. **Durante la ejecución normal del servicio:** Los pedidos nuevos, cambios de estado, edición de productos y variaciones de stock se mantienen operativos y consistentes con `PRAGMA journal_mode = WAL`, `timeout = 20` y `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 1 --threads 4`.

> [!WARNING]
> **Limitación expresa de persistencia en plan gratuito:** En el plan gratuito de Render, **los datos creados o modificados en vivo NO persisten entre reinicios, suspensiones prolongadas o nuevos despliegues**. Al reconstruirse o reiniciarse el servicio, los cambios locales sobre SQLite se pierden y se parte de los datos iniciales generados por `bash build.sh`.

### Alternativa con persistencia real (Servicio de pago con Persistent Disk)
Si en el futuro se contrata un plan de Render compatible con **Persistent Disk**:
1. Montar un disco persistente en `/var/data`.
2. Definir `DJANGO_SQLITE_PATH=/var/data/db.sqlite3` en las variables de entorno.
3. Ejecutar `python manage.py migrate --no-input && python manage.py seed_demo` al inicializar el disco montado y arrancar con `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 1 --threads 4`, conservando pedidos y cambios previos sin sobrescribirlos.

## 4. Seguridad y concurrencia SQLite verificadas

- `DEBUG=False` activa `SECURE_PROXY_SSL_HEADER`, `SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_HSTS_SECONDS=3600` y `CSRF_TRUSTED_ORIGINS`.
- Dado que SQLite no aplica bloqueo de filas en `select_for_update()`, `app/services/order_service.py` utiliza **actualizaciones condicionales atómicas con `F()`**, revalidación de cupo diario bajo transacción de escritura, reclamo atómico de `stock_descontado=True -> False` y reintento acotado ante `OperationalError` por bloqueo transitorio.
