from django.urls import path

from . import views

app_name = 'comercios'

urlpatterns = [
    path('', views.inicio, name='inicio'),
    path('c/<slug:slug>/', views.menu_comercio, name='menu'),
]
