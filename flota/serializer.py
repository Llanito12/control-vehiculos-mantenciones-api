import copy

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from . import models as mo


class ValidacionModeloMixin:
    """Ejecuta las reglas de negocio de Model.clean() también en la API REST."""

    def validate(self, attrs):
        attrs = super().validate(attrs)
        instancia = copy.copy(self.instance) if self.instance else self.Meta.model()
        for campo, valor in attrs.items():
            setattr(instancia, campo, valor)
        try:
            instancia.clean()
        except DjangoValidationError as error:
            raise serializers.ValidationError(error.message_dict)
        return attrs

    def _usuario(self):
        request = self.context.get('request')
        return request.user if request and request.user.is_authenticated else None

    def create(self, validated_data):
        instancia = self.Meta.model(**validated_data)
        instancia._usuario = self._usuario()  # queda registrado en el historial
        instancia.save()
        return instancia

    def update(self, instance, validated_data):
        for campo, valor in validated_data.items():
            setattr(instance, campo, valor)
        instance._usuario = self._usuario()
        instance.save()
        return instance


class TipoVehiculoSerializer(serializers.ModelSerializer):
    class Meta:
        model = mo.TipoVehiculo
        fields = '__all__'


class TipoMantencionSerializer(serializers.ModelSerializer):
    class Meta:
        model = mo.TipoMantencion
        fields = '__all__'


class ConductorSerializer(serializers.ModelSerializer):
    licencia_vigente = serializers.BooleanField(
        read_only=True, help_text='Calculado: indica si la licencia no está vencida.')

    class Meta:
        model = mo.Conductor
        fields = '__all__'


class TallerSerializer(serializers.ModelSerializer):
    class Meta:
        model = mo.Taller
        fields = '__all__'


class VehiculoSerializer(ValidacionModeloMixin, serializers.ModelSerializer):
    estado = serializers.CharField(
        read_only=True,
        help_text='Calculado por el sistema: DISPONIBLE, ASIGNADO, EN_MANTENCION o FUERA_SERVICIO.')
    tipo_nombre = serializers.CharField(source='tipo.nombre', read_only=True,
                                        help_text='Nombre del tipo de vehículo.')

    class Meta:
        model = mo.Vehiculo
        fields = '__all__'


class HistorialEstadoSerializer(serializers.ModelSerializer):
    patente = serializers.CharField(source='vehiculo.patente', read_only=True,
                                    help_text='Patente del vehículo.')
    usuario = serializers.StringRelatedField(help_text='Usuario que provocó el cambio de estado.')

    class Meta:
        model = mo.HistorialEstado
        fields = '__all__'


class AsignacionSerializer(ValidacionModeloMixin, serializers.ModelSerializer):
    activa = serializers.BooleanField(read_only=True,
                                      help_text='Calculado: la asignación aún no tiene fecha de fin.')

    class Meta:
        model = mo.Asignacion
        fields = '__all__'


class MantencionSerializer(ValidacionModeloMixin, serializers.ModelSerializer):
    class Meta:
        model = mo.Mantencion
        fields = '__all__'


class IncidenteSerializer(ValidacionModeloMixin, serializers.ModelSerializer):
    class Meta:
        model = mo.Incidente
        fields = '__all__'
