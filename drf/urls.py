"""Rutas principales del proyecto Control de Vehículos y Mantenciones."""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path, re_path
from drf_yasg import openapi
from drf_yasg.views import get_schema_view
from rest_framework import permissions

from flota import views

# ---------------- Documentación OpenAPI (drf-yasg) ----------------
# La documentación es pública para poder consultarla, pero los endpoints que
# describe siguen protegidos: para probarlos con "Try it out" hay que iniciar
# sesión (botón "Django Login") o usar "Authorize" con autenticación Basic.
schema_view = get_schema_view(
    openapi.Info(
        title='FlotaControl API',
        default_version='v1',
        description=(
            'API REST del sistema de Control de Vehículos y Mantenciones.\n\n'
            '**Autenticación:** sesión de Django (iniciar sesión en `/login/`) o HTTP Basic.\n\n'
            '**Autorización:** cada operación exige el permiso de modelo de Django '
            '(`view`, `add`, `change` o `delete`) que el usuario recibe a través de su grupo '
            '(Administradores, Operadores o Consultores).\n\n'
            '**Códigos de respuesta:** 200/201 éxito · 204 eliminado · 400 datos inválidos · '
            '401/403 sin autenticación o sin permiso · 404 no encontrado.'
        ),
        contact=openapi.Contact(name='Programación Backend · INACAP 2026'),
        license=openapi.License(name='Uso académico'),
    ),
    public=True,
    permission_classes=(permissions.AllowAny,),
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.bienvenida, name='bienvenida'),
    path('flota/', include('flota.urls')),

    # Autenticación con las vistas nativas de Django
    path('login/', auth_views.LoginView.as_view(redirect_authenticated_user=True), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('api-auth/', include('rest_framework.urls')),

    # Swagger / ReDoc
    re_path(r'^swagger(?P<format>\.json|\.yaml)$', schema_view.without_ui(cache_timeout=0), name='schema-json'),
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
]
