"""Permisos de la API REST basados en los permisos de modelo de Django."""
from rest_framework.permissions import DjangoModelPermissions


class PermisosModeloDjango(DjangoModelPermissions):
    """Igual que ``DjangoModelPermissions`` pero también controla la lectura.

    DRF, por defecto, sólo exige permisos para POST/PUT/PATCH/DELETE. Aquí se
    agrega ``view_<modelo>`` para GET, de modo que la API respeta exactamente
    los mismos permisos que el CRUD web:

    =========  ==========================
    Método     Permiso exigido
    =========  ==========================
    GET/HEAD   flota.view_<modelo>
    POST       flota.add_<modelo>
    PUT/PATCH  flota.change_<modelo>
    DELETE     flota.delete_<modelo>
    =========  ==========================

    Sin sesión la API responde 403 (o 401 con autenticación Basic); sin el
    permiso, responde 403.
    """
    perms_map = {
        **DjangoModelPermissions.perms_map,
        'GET': ['%(app_label)s.view_%(model_name)s'],
        'HEAD': ['%(app_label)s.view_%(model_name)s'],
    }
