from django.contrib import admin

from .models import ItemPedido, Pago, Pedido


class ItemPedidoInline(admin.TabularInline):
    model = ItemPedido
    extra = 0
    readonly_fields = ('producto', 'nombre_producto', 'precio_unitario', 'cantidad')


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ('numero', 'comercio', 'nombre_cliente', 'estado', 'total', 'pagado', 'fecha_creacion')
    list_filter = ('comercio', 'estado', 'pagado')
    inlines = [ItemPedidoInline]


@admin.register(Pago)
class PagoAdmin(admin.ModelAdmin):
    list_display = ('referencia', 'pedido', 'monto', 'fecha')
    search_fields = ('referencia',)
