from django.urls import path

from . import views

app_name = 'ordenes'

urlpatterns = [
    # Flujo cliente
    path('c/<slug:slug>/pedido/crear/', views.crear_pedido, name='crear_pedido'),
    path('c/<slug:slug>/pedido/<uuid:pedido_id>/', views.estado_pedido, name='estado_pedido'),
    path('c/<slug:slug>/pedido/<uuid:pedido_id>/reportar-pago/', views.reportar_pago, name='reportar_pago'),

    # Panel del comercio (autenticado)
    path('panel/login/', views.login_comercio, name='login'),
    path('panel/logout/', views.logout_comercio, name='logout'),
    path('panel/', views.panel_pedidos, name='panel'),
    path('panel/pedido/<uuid:pedido_id>/', views.detalle_pedido_panel, name='detalle_pedido'),
    path('panel/pedido/<uuid:pedido_id>/estado/', views.cambiar_estado, name='cambiar_estado'),
    path('panel/pedido/<uuid:pedido_id>/confirmar-pago/', views.confirmar_pago_panel, name='confirmar_pago'),

    # Webhook de pagos
    path('api/pagos/notificacion', views.webhook_pago, name='webhook_pago'),
]
