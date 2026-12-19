import os
from pathlib import Path

import environ
from django.core.wsgi import get_wsgi_application

env = environ.Env()
env.read_env(os.path.join(Path(__file__).resolve().parent.parent, '.env'))

modulo = env('DJANGO_ENV', default='pedidosweb.configuraciones.desarrollo')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', modulo)

application = get_wsgi_application()
