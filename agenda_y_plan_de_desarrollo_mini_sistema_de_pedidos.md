# Agenda de Desarrollo: Mini Sistema de Pedidos (Multi-comercio)

**Tiempo total estimado:** 4 horas  
**Stack principal:** Django + PostgreSQL  
**Entregable:** Enlace al repositorio público en GitHub  

---

## 🎯 Contexto
Sistema web mobile-first para que clientes de distintos locales de comida puedan hacer pedidos desde su celular sin registrarse ni hacer cola, con confirmación de pago vía webhook firmado y panel de gestión independiente para cada comercio.

---

## 📋 Requisitos Obligatorios y Checklist

- [ ] **1. Arquitectura de Datos (Django + PostgreSQL)**
  - Modelos: `Comercio`, `Producto` (nombre, precio en USD, foto opcional, disponible), `Pedido`, `ItemPedido` y `Pago` (o registro de transacciones para idempotencia).
  - Aislamiento estricto de datos entre comercios (multi-tenant lógico por `ForeignKey` a `Comercio`).
- [ ] **2. Vista del Cliente (Mobile-First, sin registro)**
  - URL por comercio: `/c/<slug-del-comercio>/`
  - Visualización del menú disponible.
  - Carrito/arma tu pedido, formulario con nombre y teléfono, confirmación.
  - Pantalla de recibo con número de pedido y vista de consulta de estado (`/c/<slug>/pedido/<numero>/`).
- [ ] **3. Panel del Comercio (Con autenticación)**
  - Login / Logout.
  - Listado exclusivo de los pedidos de su propio comercio.
  - Cambio de estado del pedido: `recibido` -> `en_preparacion` -> `listo` -> `entregado`.
  - Validación de permisos: un usuario no puede ver ni modificar datos de otro comercio (retornar `403` o `404`).
- [ ] **4. Pasarela de Pago Simulada (Webhook)**
  - Endpoint: `POST /api/pagos/notificacion`
  - Payload JSON: `{ "pedido": ..., "referencia": ..., "monto": ... }`
  - Seguridad: Validar firma **HMAC-SHA256** enviada en el encabezado `X-Firma` usando una clave secreta compartida.
  - Validaciones obligatorias:
    - Rechazar firmas inválidas (`401`/`403`).
    - Rechazar si el monto no coincide con el total del pedido (`400`).
    - Marcar el pedido como pagado si todo es válido (`200`).
    - **Idempotencia:** si llega la misma `referencia` dos veces, no duplicar el pago ni devolver error (`200` OK).
- [ ] **5. Configuración y Variables de Entorno**
  - Secretos, credenciales de BD y clave HMAC en `.env`.
  - Incluir `.env.example` y asegurar que `.env` esté en `.gitignore`.
- [ ] **6. Documentación y Datos de Prueba**
  - `README.md` con instrucciones claras de instalación, configuración y ejecución.
  - Comando de management (`python manage.py seed_data`) o fixture que cree 2 comercios con productos y un usuario asociado a cada comercio.
- [ ] **7. Pruebas Automatizadas**
  - Tests para el endpoint de pagos cubriendo al menos:
    - Firma válida y monto correcto.
    - Firma inválida.
    - Notificación repetida (idempotencia).

---

## ⏱️ Cronograma Sugerido (4 Horas)

### Hora 1: Configuración Base y Modelos
- **0:00 - 0:20:** Inicializar repositorio, entorno virtual, instalar Django, `psycopg2-binary`, `python-dotenv` (o `django-environ`), `Pillow` (para fotos opcionales). Configurar `settings.py`, `.env`, `.env.example` y `.gitignore`.
- **0:20 - 0:50:** Diseñar y migrar modelos (`Comercio`, `PerfilUsuario` o `OneToOneField` en usuario, `Producto`, `Pedido`, `ItemPedido`, `Pago`).
- **0:50 - 1:00:** Registrar modelos en Django Admin y crear el comando `seed_data` (2 comercios, productos y 1 usuario por comercio).

### Hora 2: Vista Pública del Cliente (Mobile-First)
- **1:00 - 1:30:** Vista `/c/<slug>/` mostrando solo productos disponibles del comercio. Diseño responsivo limpio (Bootstrap o Tailwind CDN para avanzar rápido).
- **1:30 - 2:00:** Lógica para armar y confirmar el pedido (validando precios en backend, nunca confiar en el total enviado por el cliente) y vista de consulta de estado del pedido.

### Hora 3: Panel del Comercio y Webhook de Pagos
- **2:00 - 2:30:** Autenticación (login/logout) y panel del comercio con listado de pedidos y actualización de estados. Asegurar filtrado por `comercio=request.user.comercio`.
- **2:30 - 3:00:** Implementar `POST /api/pagos/notificacion`:
  - Decorador `@csrf_exempt`.
  - Cálculo y comparación segura de HMAC (`hmac.compare_digest`).
  - Validación de monto exacto (`Decimal`).
  - Transacción atómica (`transaction.atomic`) e idempotencia con `referencia` única (`unique=True`).

### Hora 4: Pruebas, Documentación y Entrega
- **3:00 - 3:30:** Escribir pruebas automatizadas (`tests.py`) para el webhook (firma válida, firma inválida, monto incorrecto y notificación repetida) y verificar permisos entre comercios.
- **3:30 - 3:50:** Redactar `README.md` con pasos de instalación, variables de entorno, comando de seed y ejemplo de `curl` para probar el webhook.
- **3:50 - 4:00:** Revisión final (verificar que `.env` no se suba), push a GitHub y entrega del enlace.

---

## 💡 Notas Técnicas Clave para Django
- **Manejo de dinero:** Usar siempre `DecimalField(max_digits=10, decimal_places=2)` para precios y montos, nunca `FloatField`.
- **Comparación de firmas:** Usar `hmac.compare_digest(firma_recibida, firma_calculada)` para evitar ataques de temporización.
- **Idempotencia:** Guardar `referencia` con `unique=True` en el modelo de `Pago` o en `Pedido`, o verificar su existencia dentro de un bloque `with transaction.atomic():`.
- **Aislamiento de comercios:** En todas las vistas del panel, obtener los objetos usando `get_object_or_404(Pedido, id=pedido_id, comercio=request.user.comercio)`.