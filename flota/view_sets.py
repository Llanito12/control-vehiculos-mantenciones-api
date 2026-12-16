"""ViewSets de la API REST, documentados con drf-yasg (Swagger / ReDoc).

Cada ViewSet se decora con ``documentar`` para que Swagger y ReDoc muestren
un resumen, una descripción y las respuestas de error de cada operación.
Los permisos se controlan globalmente con ``flota.permisos.PermisosModeloDjango``
(ver ``REST_FRAMEWORK`` en settings.py).
"""
from django.utils.decorators import method_decorator
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from . import models as mo
from . import serializer as ser

# Respuestas de error comunes que se muestran en la documentación
R_401 = 'No autenticado: debe iniciar sesión (sesión de Django o autenticación Basic).'
R_403 = 'Prohibido: el usuario no tiene el permiso de Django requerido para esta operación.'
R_404 = 'No encontrado: no existe un registro con ese id.'
R_400 = 'Datos inválidos: se devuelve un objeto con los errores de cada campo.'

ERRORES_LECTURA = {401: R_401, 403: R_403}
ERRORES_DETALLE = {401: R_401, 403: R_403, 404: R_404}
ERRORES_ESCRITURA = {400: R_400, 401: R_401, 403: R_403}
ERRORES_ESCRITURA_DETALLE = {400: R_400, 401: R_401, 403: R_403, 404: R_404}


def documentar(singular, plural, modelo, solo_lectura=False, parametros=None):
    """Agrega documentación OpenAPI a las acciones estándar de un ViewSet."""
    operaciones = {
        'list': (f'Listar {plural}',
                 f'Devuelve todos los registros de {plural}. Requiere el permiso `flota.view_{modelo}`.',
                 ERRORES_LECTURA, parametros),
        'retrieve': (f'Ver detalle de {singular}',
                     f'Devuelve un registro de {singular} según su id. Requiere `flota.view_{modelo}`.',
                     ERRORES_DETALLE, None),
        'create': (f'Crear {singular}',
                   f'Registra un nuevo {singular}. Se validan las reglas de negocio del modelo. '
                   f'Requiere `flota.add_{modelo}`.',
                   ERRORES_ESCRITURA, None),
        'update': (f'Reemplazar {singular}',
                   f'Actualiza todos los campos de {singular}. Requiere `flota.change_{modelo}`.',
                   ERRORES_ESCRITURA_DETALLE, None),
        'partial_update': (f'Modificar parcialmente {singular}',
                           f'Actualiza sólo los campos enviados. Requiere `flota.change_{modelo}`.',
                           ERRORES_ESCRITURA_DETALLE, None),
        'destroy': (f'Eliminar {singular}',
                    f'Elimina el registro. Si tiene registros asociados (llave protegida) la base de datos '
                    f'lo impide. Requiere `flota.delete_{modelo}`.',
                    {**ERRORES_DETALLE, 204: 'Eliminado correctamente.'}, None),
    }

    def decorador(clase):
        for accion, (resumen, descripcion, respuestas, params) in operaciones.items():
            if solo_lectura and accion not in ('list', 'retrieve'):
                continue
            clase = method_decorator(name=accion, decorator=swagger_auto_schema(
                operation_summary=resumen,
                operation_description=descripcion,
                responses=respuestas,
                manual_parameters=params,
            ))(clase)
        return clase
    return decorador


# Parámetros de consulta (query params) documentados en Swagger / ReDoc
P_ESTADO_VEHICULO = openapi.Parameter(
    'estado', openapi.IN_QUERY, type=openapi.TYPE_STRING,
    enum=[e for e, _ in mo.Vehiculo.ESTADOS],
    description='Filtra por estado del vehículo.')
P_PATENTE = openapi.Parameter(
    'patente', openapi.IN_QUERY, type=openapi.TYPE_STRING,
    description='Filtra por patente (búsqueda parcial, sin distinguir mayúsculas).')
P_TIPO = openapi.Parameter(
    'tipo', openapi.IN_QUERY, type=openapi.TYPE_INTEGER,
    description='Filtra por id del tipo de vehículo.')
P_ESTADO_MANTENCION = openapi.Parameter(
    'estado', openapi.IN_QUERY, type=openapi.TYPE_STRING,
    enum=[e for e, _ in mo.Mantencion.ESTADOS],
    description='Filtra por estado de la mantención.')
P_VEHICULO = openapi.Parameter(
    'vehiculo', openapi.IN_QUERY, type=openapi.TYPE_INTEGER,
    description='Filtra por id del vehículo.')
P_TALLER = openapi.Parameter(
    'taller', openapi.IN_QUERY, type=openapi.TYPE_INTEGER,
    description='Filtra por id del taller.')


@documentar('tipo de vehículo', 'tipos de vehículo', 'tipovehiculo')
class TipoVehiculoViewSet(viewsets.ModelViewSet):
    """Catálogo de tipos de vehículo (automóvil, camioneta, furgón, camión...)."""
    queryset = mo.TipoVehiculo.objects.all()
    serializer_class = ser.TipoVehiculoSerializer


@documentar('tipo de mantención', 'tipos de mantención', 'tipomantencion')
class TipoMantencionViewSet(viewsets.ModelViewSet):
    """Catálogo de trabajos de mantención (preventiva / correctiva)."""
    queryset = mo.TipoMantencion.objects.all()
    serializer_class = ser.TipoMantencionSerializer


@documentar('conductor', 'conductores', 'conductor')
class ConductorViewSet(viewsets.ModelViewSet):
    """Conductores de la empresa, con su licencia de conducir."""
    queryset = mo.Conductor.objects.all()
    serializer_class = ser.ConductorSerializer


@documentar('taller', 'talleres', 'taller')
class TallerViewSet(viewsets.ModelViewSet):
    """Talleres en convenio."""
    queryset = mo.Taller.objects.all()
    serializer_class = ser.TallerSerializer


@documentar('vehículo', 'vehículos', 'vehiculo', parametros=[P_ESTADO_VEHICULO, P_PATENTE, P_TIPO])
class VehiculoViewSet(viewsets.ModelViewSet):
    """Vehículos de la flota. El estado se calcula automáticamente."""
    queryset = mo.Vehiculo.objects.select_related('tipo')
    serializer_class = ser.VehiculoSerializer

    def get_queryset(self):
        consulta = super().get_queryset()
        filtros = getattr(self.request, 'query_params', {})  # {} al generar el esquema OpenAPI
        if filtros.get('estado'):
            consulta = consulta.filter(estado=filtros['estado'])
        if filtros.get('patente'):
            consulta = consulta.filter(patente__icontains=filtros['patente'])
        if filtros.get('tipo', '').isdigit():
            consulta = consulta.filter(tipo_id=filtros['tipo'])
        return consulta

    @swagger_auto_schema(
        operation_summary='Historial de estados de un vehículo',
        operation_description='Devuelve la auditoría de cambios de estado del vehículo, '
                              'del más reciente al más antiguo. Requiere `flota.view_vehiculo`.',
        responses={200: ser.HistorialEstadoSerializer(many=True), **ERRORES_DETALLE},
    )
    @action(detail=True, methods=['get'])
    def historial(self, request, pk=None):
        vehiculo = self.get_object()
        registros = vehiculo.historial.select_related('usuario')
        return Response(ser.HistorialEstadoSerializer(registros, many=True).data)


@documentar('asignación', 'asignaciones', 'asignacion')
class AsignacionViewSet(viewsets.ModelViewSet):
    """Entrega de un vehículo a un conductor."""
    queryset = mo.Asignacion.objects.select_related('vehiculo', 'conductor')
    serializer_class = ser.AsignacionSerializer


@documentar('mantención', 'mantenciones', 'mantencion', parametros=[P_ESTADO_MANTENCION, P_VEHICULO, P_TALLER])
class MantencionViewSet(viewsets.ModelViewSet):
    """Ingresos de vehículos a talleres."""
    queryset = mo.Mantencion.objects.select_related('vehiculo', 'taller', 'tipo')
    serializer_class = ser.MantencionSerializer

    def get_queryset(self):
        consulta = super().get_queryset()
        filtros = getattr(self.request, 'query_params', {})  # {} al generar el esquema OpenAPI
        if filtros.get('estado'):
            consulta = consulta.filter(estado=filtros['estado'])
        if filtros.get('vehiculo', '').isdigit():
            consulta = consulta.filter(vehiculo_id=filtros['vehiculo'])
        if filtros.get('taller', '').isdigit():
            consulta = consulta.filter(taller_id=filtros['taller'])
        return consulta


@documentar('incidente', 'incidentes', 'incidente')
class IncidenteViewSet(viewsets.ModelViewSet):
    """Accidentes, fallas, multas y robos."""
    queryset = mo.Incidente.objects.select_related('vehiculo', 'conductor')
    serializer_class = ser.IncidenteSerializer


@documentar('registro de historial', 'historial de estados', 'historialestado', solo_lectura=True)
class HistorialEstadoViewSet(viewsets.ReadOnlyModelViewSet):
    """El historial es de auditoría: la API sólo permite consultarlo."""
    queryset = mo.HistorialEstado.objects.select_related('vehiculo', 'usuario')
    serializer_class = ser.HistorialEstadoSerializer
