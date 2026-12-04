from rest_framework import viewsets

from . import models as mo
from . import serializer as ser


class TipoVehiculoViewSet(viewsets.ModelViewSet):
    queryset = mo.TipoVehiculo.objects.all()
    serializer_class = ser.TipoVehiculoSerializer


class TipoMantencionViewSet(viewsets.ModelViewSet):
    queryset = mo.TipoMantencion.objects.all()
    serializer_class = ser.TipoMantencionSerializer


class ConductorViewSet(viewsets.ModelViewSet):
    queryset = mo.Conductor.objects.all()
    serializer_class = ser.ConductorSerializer


class TallerViewSet(viewsets.ModelViewSet):
    queryset = mo.Taller.objects.all()
    serializer_class = ser.TallerSerializer


class VehiculoViewSet(viewsets.ModelViewSet):
    queryset = mo.Vehiculo.objects.select_related('tipo')
    serializer_class = ser.VehiculoSerializer


class AsignacionViewSet(viewsets.ModelViewSet):
    queryset = mo.Asignacion.objects.select_related('vehiculo', 'conductor')
    serializer_class = ser.AsignacionSerializer


class MantencionViewSet(viewsets.ModelViewSet):
    queryset = mo.Mantencion.objects.select_related('vehiculo', 'taller', 'tipo')
    serializer_class = ser.MantencionSerializer


class IncidenteViewSet(viewsets.ModelViewSet):
    queryset = mo.Incidente.objects.select_related('vehiculo', 'conductor')
    serializer_class = ser.IncidenteSerializer


class HistorialEstadoViewSet(viewsets.ReadOnlyModelViewSet):
    """El historial es de auditoría: la API sólo permite consultarlo."""
    queryset = mo.HistorialEstado.objects.select_related('vehiculo', 'usuario')
    serializer_class = ser.HistorialEstadoSerializer
