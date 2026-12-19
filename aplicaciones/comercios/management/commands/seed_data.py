from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from aplicaciones.comercios.models import Comercio, PerfilComercio, Producto


class Command(BaseCommand):
    help = 'Crea datos de prueba: 2 comercios, productos y un usuario por comercio.'

    def handle(self, *args, **options):
        # Comercio 1
        comercio1, _ = Comercio.objects.get_or_create(
            slug='arepa-loca',
            defaults={'nombre': 'Arepa Loca', 'activo': True},
        )
        # Comercio 2
        comercio2, _ = Comercio.objects.get_or_create(
            slug='burger-express',
            defaults={'nombre': 'Burger Express', 'activo': True},
        )

        productos_c1 = [
            ('Arepa reina pepiada', Decimal('3.50')),
            ('Arepa de pabellon', Decimal('4.00')),
            ('Empanada de queso', Decimal('1.50')),
            ('Malta 355ml', Decimal('1.00')),
        ]
        for nombre, precio in productos_c1:
            Producto.objects.get_or_create(
                comercio=comercio1,
                nombre=nombre,
                defaults={'precio': precio, 'disponible': True},
            )

        productos_c2 = [
            ('Hamburguesa clasica', Decimal('5.00')),
            ('Hamburguesa doble', Decimal('7.50')),
            ('Papas fritas', Decimal('2.50')),
            ('Refresco 500ml', Decimal('1.25')),
        ]
        for nombre, precio in productos_c2:
            Producto.objects.get_or_create(
                comercio=comercio2,
                nombre=nombre,
                defaults={'precio': precio, 'disponible': True},
            )

        # Usuarios (uno por comercio)
        self._crear_usuario('comercio1', 'clave123', comercio1)
        self._crear_usuario('comercio2', 'clave123', comercio2)

        self.stdout.write(self.style.SUCCESS('Datos de prueba creados correctamente.'))
        self.stdout.write('Usuarios: comercio1 / clave123  |  comercio2 / clave123')

    def _crear_usuario(self, username, password, comercio):
        usuario, creado = User.objects.get_or_create(
            username=username,
            defaults={'is_staff': False, 'is_superuser': False},
        )
        if creado:
            usuario.set_password(password)
            usuario.save()
        PerfilComercio.objects.get_or_create(usuario=usuario, defaults={'comercio': comercio})
