from django.urls import path

from . import views

app_name = 'ordenes'

urlpatterns = [
    # Flujo cliente
    path('c/<slug:slug>/pedido/crear/', views.crear_pedido, name='crear_pedido'),
    path('c/<slug:slug>/pedido/<int:numero>/', views.estado_pedido, name='estado_pedido'),

    # Panel del comercio (autenticado)
    path('panel/login/', views.login_comercio, name='login'),
    path('panel/logout/', views.logout_comercio, name='logout'),
    path('panel/', views.panel_pedidos, name='panel'),
    path('panel/pedido/<int:pedido_id>/estado/', views.cambiar_estado, name='cambiar_estado'),

    # Webhook de pagos
    path('api/pagos/notificacion', views.webhook_pago, name='webhook_pago'),
]
