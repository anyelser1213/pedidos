import os

import environ

from .base import *  # noqa

# Carga el .env desde la raiz del proyecto
environ.Env.read_env(os.path.join(BASE_DIR, '.env'))

SECRET_KEY = env('SECRET_KEY', default='clave-insegura-solo-desarrollo')
DEBUG = env.bool('DEBUG', default=True)
ALLOWED_HOSTS = env.list('ALLOWED_HOSTS', default=['127.0.0.1', 'localhost'])

# Base de datos: usa DATABASE_URL del .env.
# Por defecto cae a sqlite local para facilitar el arranque.
DATABASES = {
    'default': env.db('DATABASE_URL', default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}"),
}

# Si la ruta sqlite es relativa, la anclamos a BASE_DIR del proyecto.
_nombre_db = DATABASES['default'].get('NAME', '')
if DATABASES['default'].get('ENGINE') == 'django.db.backends.sqlite3' and _nombre_db:
    if not os.path.isabs(_nombre_db):
        DATABASES['default']['NAME'] = BASE_DIR / _nombre_db
