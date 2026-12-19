import hashlib
import hmac
import json
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Max
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods, require_POST

from aplicaciones.comercios.models import Comercio, Producto

from .models import ItemPedido, Pago, Pedido


def _obtener_perfil(request):
    """Devuelve el perfil_comercio del usuario o None."""
    if not request.user.is_authenticated:
        return None
    return getattr(request.user, 'perfil_comercio', None)


@require_POST
def crear_pedido(request, slug):
    """Crea un pedido para un comercio a partir del formulario publico."""
    comercio = get_object_or_404(Comercio, slug=slug, activo=True)

    nombre = (request.POST.get('nombre') or '').strip()
    telefono = (request.POST.get('telefono') or '').strip()

    if not nombre or not telefono:
        messages.error(request, 'Debes indicar tu nombre y telefono.')
        return redirect('comercios:menu', slug=slug)

    # Armar items desde los productos disponibles del comercio.
    # Solo se aceptan cantidades enviadas como cantidad_<id>.
    items_para_crear = []
    total = Decimal('0.00')

    productos = Producto.objects.filter(comercio=comercio, disponible=True)
    productos_por_id = {str(p.id): p for p in productos}

    for clave, valor in request.POST.items():
        if not clave.startswith('cantidad_'):
            continue
        producto_id = clave.replace('cantidad_', '', 1)
        producto = productos_por_id.get(producto_id)
        if not producto:
            continue
        try:
            cantidad = int(valor)
        except (TypeError, ValueError):
            cantidad = 0
        if cantidad <= 0:
            continue
        if cantidad > 99:
            cantidad = 99

        subtotal = producto.precio * cantidad
        total += subtotal
        items_para_crear.append({
            'producto': producto,
            'nombre_producto': producto.nombre,
            'precio_unitario': producto.precio,
            'cantidad': cantidad,
        })

    if not items_para_crear:
        messages.error(request, 'Debes seleccionar al menos un producto.')
        return redirect('comercios:menu', slug=slug)

    # Crear pedido y sus items de forma atomica. El total se calcula en backend.
    with transaction.atomic():
        ultimo = Pedido.objects.filter(comercio=comercio).select_for_update().aggregate(
            max_numero=Max('numero')
        )
        siguiente_numero = (ultimo['max_numero'] or 0) + 1

        pedido = Pedido.objects.create(
            comercio=comercio,
            numero=siguiente_numero,
            nombre_cliente=nombre,
            telefono_cliente=telefono,
            total=total,
        )

        objetos_items = []
        for item in items_para_crear:
            objetos_items.append(ItemPedido(
                pedido=pedido,
                producto=item['producto'],
                nombre_producto=item['nombre_producto'],
                precio_unitario=item['precio_unitario'],
                cantidad=item['cantidad'],
            ))
        ItemPedido.objects.bulk_create(objetos_items)

    return redirect('ordenes:estado_pedido', slug=slug, numero=pedido.numero)


def estado_pedido(request, slug, numero):
    """Pantalla de recibo/consulta de estado de un pedido."""
    comercio = get_object_or_404(Comercio, slug=slug, activo=True)
    pedido = get_object_or_404(Pedido, comercio=comercio, numero=numero)
    items = pedido.items.all()
    return render(request, 'ordenes/estado.html', {
        'comercio': comercio,
        'pedido': pedido,
        'items': items,
    })


@require_http_methods(["GET", "POST"])
def login_comercio(request):
    """Login simple para usuarios de comercios."""
    if request.user.is_authenticated and _obtener_perfil(request):
        return redirect('ordenes:panel')

    error = None
    if request.method == 'POST':
        username = (request.POST.get('username') or '').strip()
        password = request.POST.get('password') or ''
        usuario = authenticate(request, username=username, password=password)
        if usuario is None:
            error = 'Usuario o clave incorrectos.'
        elif not hasattr(usuario, 'perfil_comercio'):
            error = 'Este usuario no tiene un comercio asociado.'
        else:
            login(request, usuario)
            return redirect('ordenes:panel')

    return render(request, 'ordenes/login.html', {'error': error})


def logout_comercio(request):
    """Cierra la sesion del panel."""
    logout(request)
    return redirect('ordenes:login')


@login_required
def panel_pedidos(request):
    """Lista los pedidos del comercio del usuario autenticado."""
    perfil = _obtener_perfil(request)
    if not perfil:
        return render(request, 'ordenes/sin_permiso.html', status=403)

    pedidos = Pedido.objects.filter(comercio=perfil.comercio).order_by('-fecha_creacion')
    return render(request, 'ordenes/panel.html', {
        'comercio': perfil.comercio,
        'pedidos': pedidos,
        'estados': Pedido.ESTADOS,
    })


@login_required
@require_POST
def cambiar_estado(request, pedido_id):
    """Cambia el estado de un pedido del comercio autenticado."""
    perfil = _obtener_perfil(request)
    if not perfil:
        return render(request, 'ordenes/sin_permiso.html', status=403)

    # Aislamiento: solo se puede modificar pedidos del propio comercio.
    pedido = get_object_or_404(Pedido, id=pedido_id, comercio=perfil.comercio)

    nuevo_estado = request.POST.get('estado')
    estados_validos = [valor for valor, _ in Pedido.ESTADOS]
    if nuevo_estado not in estados_validos:
        messages.error(request, 'Estado no valido.')
        return redirect('ordenes:panel')

    pedido.estado = nuevo_estado
    pedido.save(update_fields=['estado'])
    messages.success(request, f'Pedido #{pedido.numero} actualizado a "{pedido.get_estado_display()}".')
    return redirect('ordenes:panel')


@csrf_exempt
@require_POST
def webhook_pago(request):
    """
    Recibe notificaciones de pago.
    - Valida firma HMAC-SHA256 en header X-Firma.
    - Valida monto.
    - Es idempotente por referencia.
    """
    secreto = settings.PAGO_WEBHOOK_SECRET
    firma_recibida = request.headers.get('X-Firma', '')

    cuerpo = request.body or b''

    # Calcular firma esperada sobre el cuerpo crudo.
    firma_calculada = hmac.new(
        secreto.encode('utf-8'),
        cuerpo,
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(firma_recibida, firma_calculada):
        return JsonResponse({'error': 'Firma invalida'}, status=403)

    # Parsear JSON
    try:
        datos = json.loads(cuerpo.decode('utf-8'))
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({'error': 'JSON invalido'}, status=400)

    pedido_id = datos.get('pedido')
    referencia = datos.get('referencia')
    monto_raw = datos.get('monto')

    if pedido_id is None or referencia is None or monto_raw is None:
        return JsonResponse({'error': 'Campos requeridos: pedido, referencia, monto'}, status=400)

    referencia = str(referencia).strip()
    if not referencia:
        return JsonResponse({'error': 'La referencia no puede estar vacia'}, status=400)

    try:
        monto = Decimal(str(monto_raw))
    except (InvalidOperation, TypeError, ValueError):
        return JsonResponse({'error': 'Monto invalido'}, status=400)

    try:
        pedido = Pedido.objects.get(id=pedido_id)
    except (Pedido.DoesNotExist, ValueError, TypeError):
        return JsonResponse({'error': 'Pedido no encontrado'}, status=404)

    # Validar monto exacto
    if monto != pedido.total:
        return JsonResponse({'error': 'El monto no coincide con el total del pedido'}, status=400)

    # Idempotencia + registro atomico
    with transaction.atomic():
        pago_existente = Pago.objects.filter(referencia=referencia).first()
        if pago_existente:
            # Misma referencia ya procesada: no duplicar, no fallar.
            return JsonResponse({
                'ok': True,
                'mensaje': 'Notificacion ya procesada',
                'pedido': pedido.id,
                'referencia': referencia,
            }, status=200)

        try:
            Pago.objects.create(
                pedido=pedido,
                referencia=referencia,
                monto=monto,
            )
        except Exception:
            # Si llega la misma referencia en paralelo, no duplicar ni fallar.
            return JsonResponse({
                'ok': True,
                'mensaje': 'Notificacion ya procesada',
                'pedido': pedido.id,
                'referencia': referencia,
            }, status=200)

        if not pedido.pagado:
            pedido.pagado = True
            pedido.save(update_fields=['pagado'])

    return JsonResponse({
        'ok': True,
        'mensaje': 'Pago registrado',
        'pedido': pedido.id,
        'referencia': referencia,
    }, status=200)
