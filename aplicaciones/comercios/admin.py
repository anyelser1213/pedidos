from django.contrib import admin

from .models import Comercio, PerfilComercio, Producto


@admin.register(Comercio)
class ComercioAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'slug', 'activo')
    prepopulated_fields = {'slug': ('nombre',)}


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'comercio', 'precio', 'disponible')
    list_filter = ('comercio', 'disponible')


@admin.register(PerfilComercio)
class PerfilComercioAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'comercio')
    list_filter = ('comercio',)
