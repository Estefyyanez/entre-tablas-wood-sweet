#!/usr/bin/env python
"""Utilidad de linea de comandos de Django para ENTRE TABLAS."""

import os
import sys


def main() -> None:
    """Punto de entrada principal de administracion de Django."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "No se pudo importar Django. Verifica que el entorno virtual "
            "este activado y que las dependencias esten instaladas."
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
