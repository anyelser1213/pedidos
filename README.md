# Mini Sistema de Pedidos (Multi-comercio)

Sistema web mobile-first para que clientes hagan pedidos por comercio sin registrarse. Incluye panel por comercio y webhook de confirmacion de pago firmado (HMAC-SHA256).

## Stack
- Django 5 + PostgreSQL
- `django-environ` para variables de entorno

## Estructura
- `pedidosweb/` configuracion del proyecto (`configuraciones/base.py`, `desarrollo.py`, `produccion.py`)
- `aplicaciones/comercios/` comercios, productos y perfil usuario-comercio
- `aplicaciones/ordenes/` pedidos, items, pagos, panel y webhook
- `templates/` vistas HTML

## Requisitos
- Python 3.11+
- PostgreSQL

## Instalacion
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edita `.env` con tus credenciales reales (DB y secreto HMAC). **No subas `.env` al repo**.

## Base de datos y migraciones
Crea la base en PostgreSQL (ejemplo):
```sql
CREATE DATABASE pedidos_db;
```

Luego:
```bash
python manage.py migrate
python manage.py seed_data
python manage.py createsuperuser  # opcional, para /admin
python manage.py runserver
```

## Datos de prueba (seed)
`python manage.py seed_data` crea:
- Comercio `arepa-loca` (usuario: `comercio1` / clave: `clave123`)
- Comercio `burger-express` (usuario: `comercio2` / clave: `clave123`)
- Productos de ejemplo para ambos

## Rutas principales
- Inicio: `/`
- Menu publico por comercio: `/c/<slug>/` (ej. `/c/arepa-loca/`)
- Recibo/estado del pedido: `/c/<slug>/pedido/<uuid>/` (enlace privado, no adivinable)
- Login panel comercio: `/panel/login/`
- Panel pedidos (solo su comercio): `/panel/`
- Webhook pagos: `POST /api/pagos/notificacion`

## Webhook de pagos
Endpoint: `POST /api/pagos/notificacion`

Header requerido:
- `X-Firma`: HMAC-SHA256 del cuerpo JSON (raw) usando `PAGO_WEBHOOK_SECRET`.

Payload JSON:
```json
{ "pedido": "<uuid-del-pedido>", "referencia": "abc123", "monto": "10.00" }
```

Reglas:
- Firma invalida -> `403`
- Monto distinto al total del pedido -> `400`
- Pedido inexistente / JSON invalido / campos faltantes -> `400/404`
- Firma y monto validos -> marca pedido como pagado y registra pago (`200`)
- Idempotente: misma `referencia` repetida no duplica pago y responde `200`

### Ejemplo curl (firma valida)
Con el servidor corriendo y un pedido existente (ajusta `pedido` al UUID real y `monto` al total real):
```bash
SECRET="mi-secreto-hmac-super-seguro"
BODY='{"pedido":"UUID-DEL-PEDIDO","referencia":"abc123","monto":"3.50"}'
FIRMA=$(python - <<'PY'
import hashlib,hmac,os
secret=os.environ['SECRET'].encode()
body=os.environ['BODY'].encode()
print(hmac.new(secret, body, hashlib.sha256).hexdigest())
PY
)

curl -i -X POST http://127.0.0.1:8000/api/pagos/notificacion \
  -H "Content-Type: application/json" \
  -H "X-Firma: $FIRMA" \
  -d "$BODY"
```

## Pruebas
```bash
python manage.py test
```
Incluye pruebas del webhook (firma valida/monto correcto, firma invalida, monto incorrecto, idempotencia) y aislamiento entre comercios.
