import uuid
from decimal import Decimal

from django.db import models

from aplicaciones.comercios.models import Comercio, Producto


class Pedido(models.Model):
    ESTADO_RECIBIDO = 'recibido'
    ESTADO_EN_PREPARACION = 'en_preparacion'
    ESTADO_LISTO = 'listo'
    ESTADO_ENTREGADO = 'entregado'

    ESTADOS = [
        (ESTADO_RECIBIDO, 'Recibido'),
        (ESTADO_EN_PREPARACION, 'En preparación'),
        (ESTADO_LISTO, 'Listo'),
        (ESTADO_ENTREGADO, 'Entregado'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    comercio = models.ForeignKey(
        Comercio,
        on_delete=models.CASCADE,
        related_name='pedidos',
        verbose_name='Comercio',
    )
    numero = models.PositiveIntegerField("Número de pedido")
    nombre_cliente = models.CharField("Nombre del cliente", max_length=150)
    telefono_cliente = models.CharField("Teléfono del cliente", max_length=30)
    estado = models.CharField("Estado", max_length=20, choices=ESTADOS, default=ESTADO_RECIBIDO)
    total = models.DecimalField("Total (USD)", max_digits=10, decimal_places=2, default=Decimal('0.00'))
    pagado = models.BooleanField("Pagado", default=False)
    referencia_reportada = models.CharField("Referencia reportada", max_length=100, blank=True, default='')
    fecha_creacion = models.DateTimeField("Fecha de creación", auto_now_add=True)

    class Meta:
        verbose_name = 'Pedido'
        verbose_name_plural = 'Pedidos'
        db_table = 'pedidos'
        ordering = ['-fecha_creacion']
        unique_together = ('comercio', 'numero')

    def __str__(self):
        return f'Pedido #{self.numero} - {self.comercio.nombre}'


class ItemPedido(models.Model):
    pedido = models.ForeignKey(
        Pedido,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='Pedido',
    )
    producto = models.ForeignKey(
        Producto,
        on_delete=models.PROTECT,
        related_name='items_pedido',
        verbose_name='Producto',
    )
    nombre_producto = models.CharField("Nombre del producto", max_length=150)
    precio_unitario = models.DecimalField("Precio unitario (USD)", max_digits=10, decimal_places=2)
    cantidad = models.PositiveIntegerField("Cantidad", default=1)

    class Meta:
        verbose_name = 'Item de pedido'
        verbose_name_plural = 'Items de pedido'
        db_table = 'items_pedido'

    def subtotal(self):
        return self.precio_unitario * self.cantidad

    def __str__(self):
        return f'{self.cantidad} x {self.nombre_producto}'


class Pago(models.Model):
    """Registro de pagos confirmados. La referencia es única para garantizar idempotencia."""
    pedido = models.ForeignKey(
        Pedido,
        on_delete=models.CASCADE,
        related_name='pagos',
        verbose_name='Pedido',
    )
    referencia = models.CharField("Referencia", max_length=100, unique=True)
    monto = models.DecimalField("Monto (USD)", max_digits=10, decimal_places=2)
    fecha = models.DateTimeField("Fecha", auto_now_add=True)

    class Meta:
        verbose_name = 'Pago'
        verbose_name_plural = 'Pagos'
        db_table = 'pagos'

    def __str__(self):
        return f'Pago {self.referencia} - Pedido #{self.pedido.numero}'
