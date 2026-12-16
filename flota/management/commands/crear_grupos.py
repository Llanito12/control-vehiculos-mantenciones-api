"""Crea los grupos de usuarios del sistema y les asigna sus permisos.

Uso:
    python manage.py crear_grupos                 # sólo grupos y permisos
    python manage.py crear_grupos --usuarios-demo # además, un usuario por grupo

La contraseña de los usuarios de demostración NO está escrita en el código:
se lee de la variable USUARIOS_DEMO_PASSWORD del archivo .env, o se puede
entregar con --password. Si no existe ninguna, se pide por teclado.

El comando se puede ejecutar varias veces: actualiza los permisos de cada
grupo para que coincidan exactamente con lo definido aquí.
"""
from getpass import getpass

from decouple import config
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError

VER, CREAR, EDITAR, ELIMINAR = 'view', 'add', 'change', 'delete'
CRUD = (VER, CREAR, EDITAR, ELIMINAR)

# Modelos de la app flota (nombre interno de Django = model_name)
CATALOGOS = ('tipovehiculo', 'tipomantencion')
OPERACION = ('vehiculo', 'conductor', 'taller', 'asignacion', 'mantencion', 'incidente')
AUDITORIA = ('historialestado',)

# Grupo -> {modelo: acciones permitidas}
# El historial de estados es de auditoría: ningún grupo puede crearlo, editarlo
# ni eliminarlo (sólo lo genera el sistema).
GRUPOS = {
    'Administradores': {
        **{m: CRUD for m in CATALOGOS + OPERACION},
        **{m: (VER,) for m in AUDITORIA},
    },
    'Operadores': {
        **{m: (VER,) for m in CATALOGOS},
        **{m: (VER, CREAR, EDITAR) for m in OPERACION},
        **{m: (VER,) for m in AUDITORIA},
    },
    'Consultores': {
        **{m: (VER,) for m in CATALOGOS + OPERACION + AUDITORIA},
    },
}

# Permisos extra (de otras apps) para administrar usuarios y grupos en /admin/
PERMISOS_EXTRA = {
    'Administradores': [
        ('auth', 'view_user'), ('auth', 'add_user'), ('auth', 'change_user'),
        ('auth', 'view_group'), ('auth', 'change_group'), ('auth', 'view_permission'),
    ],
}

# Usuarios de demostración: nombre -> (grupo, es_staff)
USUARIOS_DEMO = {
    'admin_flota': ('Administradores', True),
    'operador': ('Operadores', False),
    'consultor': ('Consultores', False),
}


class Command(BaseCommand):
    help = 'Crea los grupos Administradores, Operadores y Consultores con sus permisos.'

    def add_arguments(self, parser):
        parser.add_argument('--usuarios-demo', action='store_true',
                            help='Crea además un usuario de prueba por cada grupo.')
        parser.add_argument('--password', default=None,
                            help='Contraseña para los usuarios de prueba (si no, usa USUARIOS_DEMO_PASSWORD del .env).')

    def handle(self, *args, **opciones):
        for nombre_grupo, permisos_por_modelo in GRUPOS.items():
            grupo, creado = Group.objects.get_or_create(name=nombre_grupo)
            permisos = []
            for modelo, acciones in permisos_por_modelo.items():
                for accion in acciones:
                    permisos.append(self._permiso('flota', f'{accion}_{modelo}'))
            for app, codigo in PERMISOS_EXTRA.get(nombre_grupo, []):
                permisos.append(self._permiso(app, codigo))
            grupo.permissions.set(permisos)
            estado = 'creado' if creado else 'actualizado'
            self.stdout.write(self.style.SUCCESS(
                f'Grupo "{nombre_grupo}" {estado} con {len(permisos)} permisos.'))

        if opciones['usuarios_demo']:
            self._crear_usuarios(opciones['password'])

    def _permiso(self, app, codigo):
        try:
            return Permission.objects.get(content_type__app_label=app, codename=codigo)
        except Permission.DoesNotExist:
            raise CommandError(f'No existe el permiso {app}.{codigo}. Ejecute primero "python manage.py migrate".')

    def _crear_usuarios(self, password):
        password = password or config('USUARIOS_DEMO_PASSWORD', default='')
        if not password:
            password = getpass('Contraseña para los usuarios de prueba: ')
        if not password:
            raise CommandError('Debe indicar una contraseña para los usuarios de prueba.')

        Usuario = get_user_model()
        for nombre, (nombre_grupo, es_staff) in USUARIOS_DEMO.items():
            usuario, creado = Usuario.objects.get_or_create(username=nombre)
            usuario.is_staff = es_staff
            usuario.set_password(password)  # se guarda con hash, nunca en texto plano
            usuario.save()
            usuario.groups.set([Group.objects.get(name=nombre_grupo)])
            estado = 'creado' if creado else 'actualizado'
            self.stdout.write(self.style.SUCCESS(
                f'Usuario "{nombre}" {estado} en el grupo {nombre_grupo}.'))
