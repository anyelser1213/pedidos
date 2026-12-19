from django.shortcuts import get_object_or_404, redirect, render

from .models import Comercio


def inicio(request):
    """Pagina de inicio simple: lista comercios activos."""
    comercios = Comercio.objects.filter(activo=True).order_by('nombre')
    return render(request, 'comercios/inicio.html', {'comercios': comercios})


def menu_comercio(request, slug):
    """Muestra el menu publico de un comercio (mobile-first)."""
    comercio = get_object_or_404(Comercio, slug=slug, activo=True)
    productos = comercio.productos.filter(disponible=True).order_by('nombre')
    return render(request, 'comercios/menu.html', {
        'comercio': comercio,
        'productos': productos,
    })
