import hashlib
import hmac
import json
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from aplicaciones.comercios.models import Comercio, PerfilComercio, Producto

from .models import Pago, Pedido


class WebhookPagoTests(TestCase):
    def setUp(self):
        self.comercio = Comercio.objects.create(nombre='Comercio Test', slug='comercio-test', activo=True)
        self.producto = Producto.objects.create(
            comercio=self.comercio,
            nombre='Producto 1',
            precio=Decimal('10.00'),
            disponible=True,
        )
        self.pedido = Pedido.objects.create(
            comercio=self.comercio,
            numero=1,
            nombre_cliente='Juan',
            telefono_cliente='04120000000',
            total=Decimal('10.00'),
        )
        self.url = reverse('ordenes:webhook_pago')
        self.secreto = 'test-secreto'

    def _firmar(self, cuerpo_bytes, secreto=None):
        clave = (secreto or self.secreto).encode('utf-8')
        return hmac.new(clave, cuerpo_bytes, hashlib.sha256).hexdigest()

    def _post_webhook(self, payload, secreto=None, firma=None):
        cuerpo = json.dumps(payload).encode('utf-8')
        firma_header = firma if firma is not None else self._firmar(cuerpo, secreto=secreto)
        return self.client.post(
            self.url,
            data=cuerpo,
            content_type='application/json',
            HTTP_X_FIRMA=firma_header,
        )

    def test_firma_valida_y_monto_correcto_marca_pagado(self):
        with self.settings(PAGO_WEBHOOK_SECRET=self.secreto):
            response = self._post_webhook({
                'pedido': str(self.pedido.id),
                'referencia': 'ref-001',
                'monto': '10.00',
            })

        self.assertEqual(response.status_code, 200)
        self.pedido.refresh_from_db()
        self.assertTrue(self.pedido.pagado)
        self.assertEqual(Pago.objects.count(), 1)
        pago = Pago.objects.first()
        self.assertEqual(pago.referencia, 'ref-001')
        self.assertEqual(pago.monto, Decimal('10.00'))

    def test_firma_invalida_rechaza(self):
        with self.settings(PAGO_WEBHOOK_SECRET=self.secreto):
            response = self._post_webhook({
                'pedido': str(self.pedido.id),
                'referencia': 'ref-002',
                'monto': '10.00',
            }, firma='firma-mala')

        self.assertEqual(response.status_code, 403)
        self.pedido.refresh_from_db()
        self.assertFalse(self.pedido.pagado)
        self.assertEqual(Pago.objects.count(), 0)

    def test_monto_incorrecto_rechaza(self):
        with self.settings(PAGO_WEBHOOK_SECRET=self.secreto):
            response = self._post_webhook({
                'pedido': str(self.pedido.id),
                'referencia': 'ref-003',
                'monto': '5.00',
            })

        self.assertEqual(response.status_code, 400)
        self.pedido.refresh_from_db()
        self.assertFalse(self.pedido.pagado)
        self.assertEqual(Pago.objects.count(), 0)

    def test_notificacion_repetida_es_idempotente(self):
        payload = {
            'pedido': str(self.pedido.id),
            'referencia': 'ref-004',
            'monto': '10.00',
        }
        with self.settings(PAGO_WEBHOOK_SECRET=self.secreto):
            r1 = self._post_webhook(payload)
            r2 = self._post_webhook(payload)

        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r2.status_code, 200)
        self.pedido.refresh_from_db()
        self.assertTrue(self.pedido.pagado)
        self.assertEqual(Pago.objects.count(), 1)


class AislamientoComercioTests(TestCase):
    def setUp(self):
        self.comercio_a = Comercio.objects.create(nombre='A', slug='a', activo=True)
        self.comercio_b = Comercio.objects.create(nombre='B', slug='b', activo=True)

        self.user_a = User.objects.create_user(username='usera', password='pass12345')
        self.user_b = User.objects.create_user(username='userb', password='pass12345')
        PerfilComercio.objects.create(usuario=self.user_a, comercio=self.comercio_a)
        PerfilComercio.objects.create(usuario=self.user_b, comercio=self.comercio_b)

        self.pedido_b = Pedido.objects.create(
            comercio=self.comercio_b,
            numero=1,
            nombre_cliente='Cliente B',
            telefono_cliente='000',
            total=Decimal('5.00'),
        )

    def test_usuario_no_puede_cambiar_estado_de_otro_comercio(self):
        self.client.login(username='usera', password='pass12345')
        url = reverse('ordenes:cambiar_estado', args=[self.pedido_b.id])
        response = self.client.post(url, {'estado': 'listo'})

        # Debe responder 404 porque el pedido no pertenece al comercio del usuario
        self.assertEqual(response.status_code, 404)
        self.pedido_b.refresh_from_db()
        self.assertEqual(self.pedido_b.estado, Pedido.ESTADO_RECIBIDO)

    def test_panel_solo_muestra_pedidos_del_comercio(self):
        Pedido.objects.create(
            comercio=self.comercio_a,
            numero=1,
            nombre_cliente='Cliente A',
            telefono_cliente='111',
            total=Decimal('3.00'),
        )
        self.client.login(username='usera', password='pass12345')
        response = self.client.get(reverse('ordenes:panel'))

        self.assertEqual(response.status_code, 200)
        pedidos = list(response.context['pedidos'])
        self.assertEqual(len(pedidos), 1)
        self.assertEqual(pedidos[0].comercio, self.comercio_a)
