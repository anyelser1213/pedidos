#!/usr/bin/env python
"""Utilidad de linea de comandos de Django."""
import os
import sys
from pathlib import Path

import environ

env = environ.Env()
env.read_env(os.path.join(Path(__file__).resolve().parent, '.env'))


def main():
    """Ejecuta tareas administrativas."""
    modulo_configuracion = env(
        'DJANGO_ENV',
        default='pedidosweb.configuraciones.desarrollo',
    )
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', modulo_configuracion)

    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "No se pudo importar Django. Verifica que este instalado y que "
            "el entorno virtual este activo."
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
