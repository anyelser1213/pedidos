from django.contrib.auth.models import User
from django.db import models


class Comercio(models.Model):
    nombre = models.CharField("Nombre", max_length=150)
    slug = models.SlugField("Slug", max_length=80, unique=True)
    activo = models.BooleanField("Activo", default=True)

    class Meta:
        verbose_name = 'Comercio'
        verbose_name_plural = 'Comercios'
        db_table = 'comercios'

    def __str__(self):
        return self.nombre


class PerfilComercio(models.Model):
    """Vincula un usuario del sistema con un comercio."""
    usuario = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='perfil_comercio',
        verbose_name='Usuario',
    )
    comercio = models.ForeignKey(
        Comercio,
        on_delete=models.CASCADE,
        related_name='perfiles',
        verbose_name='Comercio',
    )

    class Meta:
        verbose_name = 'Perfil de comercio'
        verbose_name_plural = 'Perfiles de comercio'
        db_table = 'perfiles_comercio'

    def __str__(self):
        return f'{self.usuario.username} - {self.comercio.nombre}'


class Producto(models.Model):
    comercio = models.ForeignKey(
        Comercio,
        on_delete=models.CASCADE,
        related_name='productos',
        verbose_name='Comercio',
    )
    nombre = models.CharField("Nombre", max_length=150)
    precio = models.DecimalField("Precio (USD)", max_digits=10, decimal_places=2)
    foto = models.ImageField("Foto", upload_to='productos/', blank=True, null=True)
    disponible = models.BooleanField("Disponible", default=True)

    class Meta:
        verbose_name = 'Producto'
        verbose_name_plural = 'Productos'
        db_table = 'productos'
        ordering = ['nombre']

    def __str__(self):
        return f'{self.nombre} ({self.comercio.nombre})'
