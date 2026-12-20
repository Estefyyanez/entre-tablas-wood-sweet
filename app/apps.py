"""Configuracion de la app Django e integridad referencial SQLite."""

from django.apps import AppConfig
from django.db.backends.signals import connection_created


def _activar_foreign_keys_sqlite(sender, connection, **kwargs) -> None:
    """Activa PRAGMA foreign_keys, busy_timeout y WAL en cada conexion SQLite."""
    if connection.vendor == "sqlite":
        with connection.cursor() as cursor:
            cursor.execute("PRAGMA foreign_keys = ON;")
            cursor.execute("PRAGMA busy_timeout = 5000;")
            db_name = str(connection.settings_dict.get("NAME", ""))
            if db_name and db_name != ":memory:":
                cursor.execute("PRAGMA journal_mode = WAL;")


class EntreTablasAppConfig(AppConfig):
    """Configuracion de aplicacion para ENTRE TABLAS."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "app"
    verbose_name = "ENTRE TABLAS | by Wood & Sweet"

    def ready(self) -> None:
        """Conecta la senal de activacion de claves foraneas en SQLite."""
        connection_created.connect(_activar_foreign_keys_sqlite)
