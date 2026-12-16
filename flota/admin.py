from django.contrib import admin

from . import models as mo


@admin.register(mo.TipoVehiculo)
class TipoVehiculoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'capacidad_carga_kg', 'habilitado')


@admin.register(mo.TipoMantencion)
class TipoMantencionAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'categoria', 'frecuencia_km', 'habilitado')


@admin.register(mo.Conductor)
class ConductorAdmin(admin.ModelAdmin):
    list_display = ('rut', 'nombres', 'apellidos', 'clase_licencia', 'vencimiento_licencia', 'habilitado')
    search_fields = ('rut', 'nombres', 'apellidos')


@admin.register(mo.Taller)
class TallerAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'rut', 'comuna', 'telefono', 'habilitado')


@admin.register(mo.Vehiculo)
class VehiculoAdmin(admin.ModelAdmin):
    list_display = ('patente', 'marca', 'modelo', 'tipo', 'estado', 'kilometraje', 'habilitado')
    list_filter = ('estado', 'tipo')
    search_fields = ('patente', 'marca', 'modelo')
    readonly_fields = ('estado',)


@admin.register(mo.Asignacion)
class AsignacionAdmin(admin.ModelAdmin):
    list_display = ('vehiculo', 'conductor', 'fecha_inicio', 'fecha_fin')


@admin.register(mo.Mantencion)
class MantencionAdmin(admin.ModelAdmin):
    list_display = ('id', 'vehiculo', 'tipo', 'taller', 'estado', 'fecha_ingreso', 'costo')
    list_filter = ('estado', 'taller')


@admin.register(mo.Incidente)
class IncidenteAdmin(admin.ModelAdmin):
    list_display = ('id', 'vehiculo', 'tipo', 'gravedad', 'fecha', 'resuelto')
    list_filter = ('tipo', 'gravedad', 'resuelto')


@admin.register(mo.HistorialEstado)
class HistorialEstadoAdmin(admin.ModelAdmin):
    list_display = ('fecha', 'vehiculo', 'estado_anterior', 'estado_nuevo', 'usuario')
    readonly_fields = [f.name for f in mo.HistorialEstado._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


# Encabezados del sitio de administración (gestión de usuarios, grupos y permisos)
admin.site.site_header = 'FlotaControl · Administración'
admin.site.site_title = 'FlotaControl'
admin.site.index_title = 'Usuarios, grupos, permisos y datos de la flota'
