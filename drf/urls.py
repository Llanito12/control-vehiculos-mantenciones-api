"""Rutas principales del proyecto Control de Vehículos y Mantenciones."""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from flota import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.bienvenida, name='bienvenida'),
    path('flota/', include('flota.urls')),

    path('login/', auth_views.LoginView.as_view(), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('api-auth/', include('rest_framework.urls')),
]
