from django.urls import include, path
from rest_framework import routers

from flota import view_sets, views

# ---------------- API REST (ViewSets + Router) ----------------
enrutador = routers.DefaultRouter()
enrutador.register(r'tipos_vehiculo', view_sets.TipoVehiculoViewSet)
enrutador.register(r'vehiculos', view_sets.VehiculoViewSet)
enrutador.register(r'conductores', view_sets.ConductorViewSet)
enrutador.register(r'talleres', view_sets.TallerViewSet)
enrutador.register(r'tipos_mantencion', view_sets.TipoMantencionViewSet)
enrutador.register(r'mantenciones', view_sets.MantencionViewSet)
enrutador.register(r'asignaciones', view_sets.AsignacionViewSet)
enrutador.register(r'incidentes', view_sets.IncidenteViewSet)
enrutador.register(r'historial', view_sets.HistorialEstadoViewSet)

# ---------------- CRUD web (vistas basadas en clases) ----------------
urlpatterns = [
    path('api/', include(enrutador.urls)),

    path('panel/', views.Panel.as_view(), name='panel'),
    path('mi_sesion/', views.MiSesion.as_view(), name='mi_sesion'),

    path('tipo_vehiculo/listado_tipos_vehiculo/', views.ListadoTiposVehiculo.as_view(), name='listado_tipos_vehiculo'),
    path('tipo_vehiculo/crear_tipo_vehiculo/', views.CrearTipoVehiculo.as_view(), name='crear_tipo_vehiculo'),
    path('tipo_vehiculo/<int:pk>/detalle_tipo_vehiculo/', views.DetalleTipoVehiculo.as_view(), name='detalle_tipo_vehiculo'),
    path('tipo_vehiculo/<int:pk>/actualizar_tipo_vehiculo/', views.ActualizarTipoVehiculo.as_view(), name='actualizar_tipo_vehiculo'),
    path('tipo_vehiculo/<int:pk>/eliminar_tipo_vehiculo/', views.EliminarTipoVehiculo.as_view(), name='eliminar_tipo_vehiculo'),

    path('vehiculo/listado_vehiculos/', views.ListadoVehiculos.as_view(), name='listado_vehiculos'),
    path('vehiculo/crear_vehiculo/', views.CrearVehiculo.as_view(), name='crear_vehiculo'),
    path('vehiculo/<int:pk>/detalle_vehiculo/', views.DetalleVehiculo.as_view(), name='detalle_vehiculo'),
    path('vehiculo/<int:pk>/actualizar_vehiculo/', views.ActualizarVehiculo.as_view(), name='actualizar_vehiculo'),
    path('vehiculo/<int:pk>/eliminar_vehiculo/', views.EliminarVehiculo.as_view(), name='eliminar_vehiculo'),

    path('conductor/listado_conductores/', views.ListadoConductores.as_view(), name='listado_conductores'),
    path('conductor/crear_conductor/', views.CrearConductor.as_view(), name='crear_conductor'),
    path('conductor/<int:pk>/detalle_conductor/', views.DetalleConductor.as_view(), name='detalle_conductor'),
    path('conductor/<int:pk>/actualizar_conductor/', views.ActualizarConductor.as_view(), name='actualizar_conductor'),
    path('conductor/<int:pk>/eliminar_conductor/', views.EliminarConductor.as_view(), name='eliminar_conductor'),

    path('taller/listado_talleres/', views.ListadoTalleres.as_view(), name='listado_talleres'),
    path('taller/crear_taller/', views.CrearTaller.as_view(), name='crear_taller'),
    path('taller/<int:pk>/detalle_taller/', views.DetalleTaller.as_view(), name='detalle_taller'),
    path('taller/<int:pk>/actualizar_taller/', views.ActualizarTaller.as_view(), name='actualizar_taller'),
    path('taller/<int:pk>/eliminar_taller/', views.EliminarTaller.as_view(), name='eliminar_taller'),

    path('tipo_mantencion/listado_tipos_mantencion/', views.ListadoTiposMantencion.as_view(), name='listado_tipos_mantencion'),
    path('tipo_mantencion/crear_tipo_mantencion/', views.CrearTipoMantencion.as_view(), name='crear_tipo_mantencion'),
    path('tipo_mantencion/<int:pk>/detalle_tipo_mantencion/', views.DetalleTipoMantencion.as_view(), name='detalle_tipo_mantencion'),
    path('tipo_mantencion/<int:pk>/actualizar_tipo_mantencion/', views.ActualizarTipoMantencion.as_view(), name='actualizar_tipo_mantencion'),
    path('tipo_mantencion/<int:pk>/eliminar_tipo_mantencion/', views.EliminarTipoMantencion.as_view(), name='eliminar_tipo_mantencion'),

    path('mantencion/listado_mantenciones/', views.ListadoMantenciones.as_view(), name='listado_mantenciones'),
    path('mantencion/crear_mantencion/', views.CrearMantencion.as_view(), name='crear_mantencion'),
    path('mantencion/<int:pk>/detalle_mantencion/', views.DetalleMantencion.as_view(), name='detalle_mantencion'),
    path('mantencion/<int:pk>/actualizar_mantencion/', views.ActualizarMantencion.as_view(), name='actualizar_mantencion'),
    path('mantencion/<int:pk>/eliminar_mantencion/', views.EliminarMantencion.as_view(), name='eliminar_mantencion'),

    path('asignacion/listado_asignaciones/', views.ListadoAsignaciones.as_view(), name='listado_asignaciones'),
    path('asignacion/crear_asignacion/', views.CrearAsignacion.as_view(), name='crear_asignacion'),
    path('asignacion/<int:pk>/detalle_asignacion/', views.DetalleAsignacion.as_view(), name='detalle_asignacion'),
    path('asignacion/<int:pk>/actualizar_asignacion/', views.ActualizarAsignacion.as_view(), name='actualizar_asignacion'),
    path('asignacion/<int:pk>/eliminar_asignacion/', views.EliminarAsignacion.as_view(), name='eliminar_asignacion'),

    path('incidente/listado_incidentes/', views.ListadoIncidentes.as_view(), name='listado_incidentes'),
    path('incidente/crear_incidente/', views.CrearIncidente.as_view(), name='crear_incidente'),
    path('incidente/<int:pk>/detalle_incidente/', views.DetalleIncidente.as_view(), name='detalle_incidente'),
    path('incidente/<int:pk>/actualizar_incidente/', views.ActualizarIncidente.as_view(), name='actualizar_incidente'),
    path('incidente/<int:pk>/eliminar_incidente/', views.EliminarIncidente.as_view(), name='eliminar_incidente'),

    # Historial de auditoría: sólo listado y detalle (ver README)
    path('historial/listado_historial/', views.ListadoHistorial.as_view(), name='listado_historial'),
    path('historial/<int:pk>/detalle_historial/', views.DetalleHistorial.as_view(), name='detalle_historial'),
]
