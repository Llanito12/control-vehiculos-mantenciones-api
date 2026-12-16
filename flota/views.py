from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Count, Q, Sum
from django.db.models.deletion import ProtectedError
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.generic import (CreateView, DeleteView, DetailView, ListView,
                                  TemplateView, UpdateView)

from . import forms as fo
from . import models as mo


# ---------------------------------------------------------------------------
# Vista pública
# ---------------------------------------------------------------------------

def bienvenida(request):
    """Única vista pública: página de bienvenida con información general."""
    contexto = {
        'total_vehiculos': mo.Vehiculo.objects.filter(habilitado=True).count(),
        'total_talleres': mo.Taller.objects.filter(habilitado=True).count(),
        'total_conductores': mo.Conductor.objects.filter(habilitado=True).count(),
    }
    return render(request, 'bienvenida.html', contexto)


# ---------------------------------------------------------------------------
# Mixins reutilizables
# ---------------------------------------------------------------------------

class ContextoMixin:
    """Entrega a las plantillas el título de la pantalla y la ruta del listado."""
    titulo = ''
    url_listado = ''

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto['titulo'] = self.titulo
        contexto['url_listado'] = self.url_listado
        contexto['nombre_plural'] = self.model._meta.verbose_name_plural
        return contexto


class PermisoModeloMixin(PermissionRequiredMixin):
    """Calcula automáticamente el permiso CRUD de Django que exige la vista.

    Django crea 4 permisos por modelo: view_, add_, change_ y delete_<modelo>.
    Cada vista indica su ``accion`` y este mixin arma el nombre completo, por
    ejemplo ``flota.change_vehiculo``. Si el usuario:
      * no ha iniciado sesión  -> se redirige al login (LOGIN_URL);
      * no tiene el permiso    -> recibe HTTP 403 (plantilla 403.html).
    """
    accion = 'view'

    def get_permission_required(self):
        if self.permission_required:          # permiso escrito a mano en la vista
            return super().get_permission_required()
        opciones = self.model._meta
        return (f'{opciones.app_label}.{self.accion}_{opciones.model_name}',)


class VerMixin(LoginRequiredMixin, PermisoModeloMixin):
    """ListView / DetailView: exige sesión iniciada y permiso ``view_<modelo>``."""
    accion = 'view'


class FormularioMixin(LoginRequiredMixin, PermisoModeloMixin, SuccessMessageMixin, ContextoMixin):
    """Base para CreateView / UpdateView: registra el usuario para la auditoría."""
    template_name = 'flota/comun/formulario.html'

    def form_valid(self, form):
        form.instance._usuario = self.request.user
        return super().form_valid(form)


class CrearMixin(FormularioMixin):
    """CreateView: exige permiso ``add_<modelo>``."""
    accion = 'add'


class EditarMixin(FormularioMixin):
    """UpdateView: exige permiso ``change_<modelo>``."""
    accion = 'change'


class EliminarMixin(LoginRequiredMixin, PermisoModeloMixin, ContextoMixin):
    """Base para DeleteView: exige permiso ``delete_<modelo>``, pide confirmación
    y controla los registros protegidos por llaves foráneas."""
    accion = 'delete'
    template_name = 'flota/comun/eliminar.html'

    def form_valid(self, form):
        self.object._usuario = self.request.user
        nombre = str(self.object)
        try:
            self.object.delete()
        except ProtectedError as error:
            relacionados = list(error.protected_objects)
            return self.render_to_response(self.get_context_data(
                protegidos=relacionados[:10], total_protegidos=len(relacionados)))
        messages.success(self.request, f'"{nombre}" fue eliminado correctamente.')
        return redirect(self.get_success_url())


# ---------------------------------------------------------------------------
# Panel de indicadores (privado)
# ---------------------------------------------------------------------------

class Panel(LoginRequiredMixin, TemplateView):
    template_name = 'flota/panel.html'

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        hoy = date.today()
        hace_30 = hoy - timedelta(days=30)
        en_30 = hoy + timedelta(days=30)

        vehiculos = mo.Vehiculo.objects.filter(habilitado=True)
        total = vehiculos.count()
        por_estado = {e: 0 for e, _ in mo.Vehiculo.ESTADOS}
        for fila in vehiculos.values('estado').annotate(total=Count('id')):
            por_estado[fila['estado']] = fila['total']
        contexto['estados'] = [
            {'clave': clave, 'nombre': nombre, 'total': por_estado[clave],
             'porcentaje': round(por_estado[clave] * 100 / total) if total else 0}
            for clave, nombre in mo.Vehiculo.ESTADOS
        ]
        contexto['total_vehiculos'] = total
        contexto['utilizacion'] = round(
            (por_estado[mo.Vehiculo.ASIGNADO] * 100) / total) if total else 0

        mantenciones_mes = mo.Mantencion.objects.filter(fecha_ingreso__gte=hace_30)
        contexto['mantenciones_30'] = mantenciones_mes.count()
        contexto['costo_30'] = mantenciones_mes.exclude(
            estado=mo.Mantencion.CANCELADA).aggregate(t=Sum('costo'))['t'] or 0
        contexto['costo_anio'] = mo.Mantencion.objects.filter(
            fecha_ingreso__year=hoy.year).exclude(
            estado=mo.Mantencion.CANCELADA).aggregate(t=Sum('costo'))['t'] or 0
        contexto['incidentes_abiertos'] = mo.Incidente.objects.filter(resuelto=False).count()

        contexto['top_costos'] = (mo.Vehiculo.objects
                                  .annotate(gasto=Sum('mantenciones__costo',
                                                      filter=~Q(mantenciones__estado=mo.Mantencion.CANCELADA)),
                                            cantidad=Count('mantenciones'))
                                  .filter(gasto__gt=0).order_by('-gasto')[:5])
        contexto['talleres_uso'] = (mo.Taller.objects
                                    .annotate(cantidad=Count('mantenciones'))
                                    .filter(cantidad__gt=0).order_by('-cantidad')[:5])
        contexto['licencias_por_vencer'] = mo.Conductor.objects.filter(
            habilitado=True, vencimiento_licencia__lte=en_30).order_by('vencimiento_licencia')
        contexto['revisiones_por_vencer'] = vehiculos.filter(
            vencimiento_revision_tecnica__lte=en_30).order_by('vencimiento_revision_tecnica')
        contexto['actividad_reciente'] = mo.HistorialEstado.objects.select_related(
            'vehiculo', 'usuario')[:8]
        contexto['actividad_usuarios'] = (mo.HistorialEstado.objects
                                          .filter(fecha__date__gte=hace_30, usuario__isnull=False)
                                          .values('usuario__username')
                                          .annotate(total=Count('id')).order_by('-total')[:5])
        return contexto


# ---------------------------------------------------------------------------
# Tipos de vehículo
# ---------------------------------------------------------------------------

class ListadoTiposVehiculo(VerMixin, ListView):
    model = mo.TipoVehiculo
    template_name = 'flota/tipo_vehiculo/lista_tipos_vehiculo.html'

    def get_queryset(self):
        return mo.TipoVehiculo.objects.annotate(cantidad=Count('vehiculos'))


class DetalleTipoVehiculo(VerMixin, DetailView):
    model = mo.TipoVehiculo
    template_name = 'flota/tipo_vehiculo/detalle_tipo_vehiculo.html'
    context_object_name = 'tipo'


class CrearTipoVehiculo(CrearMixin, CreateView):
    model = mo.TipoVehiculo
    form_class = fo.FormularioTipoVehiculo
    titulo = 'Registrar tipo de vehículo'
    url_listado = 'listado_tipos_vehiculo'
    success_url = reverse_lazy('listado_tipos_vehiculo')
    success_message = 'Tipo de vehículo "%(nombre)s" creado correctamente.'


class ActualizarTipoVehiculo(EditarMixin, UpdateView):
    model = mo.TipoVehiculo
    form_class = fo.FormularioTipoVehiculo
    titulo = 'Editar tipo de vehículo'
    url_listado = 'listado_tipos_vehiculo'
    success_url = reverse_lazy('listado_tipos_vehiculo')
    success_message = 'Tipo de vehículo "%(nombre)s" actualizado correctamente.'


class EliminarTipoVehiculo(EliminarMixin, DeleteView):
    model = mo.TipoVehiculo
    titulo = 'Eliminar tipo de vehículo'
    url_listado = 'listado_tipos_vehiculo'
    success_url = reverse_lazy('listado_tipos_vehiculo')


# ---------------------------------------------------------------------------
# Vehículos
# ---------------------------------------------------------------------------

class ListadoVehiculos(VerMixin, ListView):
    model = mo.Vehiculo
    template_name = 'flota/vehiculo/lista_vehiculos.html'

    def get_queryset(self):
        consulta = mo.Vehiculo.objects.select_related('tipo')
        self.filtro = fo.FiltroVehiculoForm(self.request.GET or None)
        if self.filtro.is_valid():
            datos = self.filtro.cleaned_data
            if datos['q']:
                consulta = consulta.filter(Q(patente__icontains=datos['q']) |
                                           Q(marca__icontains=datos['q']) |
                                           Q(modelo__icontains=datos['q']))
            if datos['estado']:
                consulta = consulta.filter(estado=datos['estado'])
            if datos['tipo']:
                consulta = consulta.filter(tipo=datos['tipo'])
        return consulta

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto['filtro'] = self.filtro
        return contexto


class DetalleVehiculo(VerMixin, DetailView):
    model = mo.Vehiculo
    template_name = 'flota/vehiculo/detalle_vehiculo.html'
    context_object_name = 'vehiculo'

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        v = self.object
        contexto['mantenciones'] = v.mantenciones.select_related('taller', 'tipo')[:10]
        contexto['asignaciones'] = v.asignaciones.select_related('conductor')[:10]
        contexto['incidentes'] = v.incidentes.all()[:10]
        contexto['historial'] = v.historial.select_related('usuario')[:10]
        contexto['gasto_total'] = v.mantenciones.exclude(
            estado=mo.Mantencion.CANCELADA).aggregate(t=Sum('costo'))['t'] or 0
        return contexto


class CrearVehiculo(CrearMixin, CreateView):
    model = mo.Vehiculo
    form_class = fo.FormularioVehiculo
    titulo = 'Registrar vehículo'
    url_listado = 'listado_vehiculos'
    success_url = reverse_lazy('listado_vehiculos')
    success_message = 'Vehículo %(patente)s registrado correctamente.'


class ActualizarVehiculo(EditarMixin, UpdateView):
    model = mo.Vehiculo
    form_class = fo.FormularioVehiculo
    titulo = 'Editar vehículo'
    url_listado = 'listado_vehiculos'
    success_url = reverse_lazy('listado_vehiculos')
    success_message = 'Vehículo %(patente)s actualizado correctamente.'


class EliminarVehiculo(EliminarMixin, DeleteView):
    model = mo.Vehiculo
    titulo = 'Eliminar vehículo'
    url_listado = 'listado_vehiculos'
    success_url = reverse_lazy('listado_vehiculos')


# ---------------------------------------------------------------------------
# Conductores
# ---------------------------------------------------------------------------

class ListadoConductores(VerMixin, ListView):
    model = mo.Conductor
    template_name = 'flota/conductor/lista_conductores.html'


class DetalleConductor(VerMixin, DetailView):
    model = mo.Conductor
    template_name = 'flota/conductor/detalle_conductor.html'
    context_object_name = 'conductor'


class CrearConductor(CrearMixin, CreateView):
    model = mo.Conductor
    form_class = fo.FormularioConductor
    titulo = 'Registrar conductor'
    url_listado = 'listado_conductores'
    success_url = reverse_lazy('listado_conductores')
    success_message = 'Conductor %(nombres)s %(apellidos)s registrado correctamente.'


class ActualizarConductor(EditarMixin, UpdateView):
    model = mo.Conductor
    form_class = fo.FormularioConductor
    titulo = 'Editar conductor'
    url_listado = 'listado_conductores'
    success_url = reverse_lazy('listado_conductores')
    success_message = 'Conductor %(nombres)s %(apellidos)s actualizado correctamente.'


class EliminarConductor(EliminarMixin, DeleteView):
    model = mo.Conductor
    titulo = 'Eliminar conductor'
    url_listado = 'listado_conductores'
    success_url = reverse_lazy('listado_conductores')


# ---------------------------------------------------------------------------
# Talleres
# ---------------------------------------------------------------------------

class ListadoTalleres(VerMixin, ListView):
    model = mo.Taller
    template_name = 'flota/taller/lista_talleres.html'

    def get_queryset(self):
        return mo.Taller.objects.annotate(
            cantidad=Count('mantenciones'),
            gasto=Sum('mantenciones__costo', filter=~Q(mantenciones__estado=mo.Mantencion.CANCELADA)))


class DetalleTaller(VerMixin, DetailView):
    model = mo.Taller
    template_name = 'flota/taller/detalle_taller.html'
    context_object_name = 'taller'


class CrearTaller(CrearMixin, CreateView):
    model = mo.Taller
    form_class = fo.FormularioTaller
    titulo = 'Registrar taller'
    url_listado = 'listado_talleres'
    success_url = reverse_lazy('listado_talleres')
    success_message = 'Taller "%(nombre)s" registrado correctamente.'


class ActualizarTaller(EditarMixin, UpdateView):
    model = mo.Taller
    form_class = fo.FormularioTaller
    titulo = 'Editar taller'
    url_listado = 'listado_talleres'
    success_url = reverse_lazy('listado_talleres')
    success_message = 'Taller "%(nombre)s" actualizado correctamente.'


class EliminarTaller(EliminarMixin, DeleteView):
    model = mo.Taller
    titulo = 'Eliminar taller'
    url_listado = 'listado_talleres'
    success_url = reverse_lazy('listado_talleres')


# ---------------------------------------------------------------------------
# Tipos de mantención
# ---------------------------------------------------------------------------

class ListadoTiposMantencion(VerMixin, ListView):
    model = mo.TipoMantencion
    template_name = 'flota/tipo_mantencion/lista_tipos_mantencion.html'

    def get_queryset(self):
        return mo.TipoMantencion.objects.annotate(cantidad=Count('mantenciones'))


class DetalleTipoMantencion(VerMixin, DetailView):
    model = mo.TipoMantencion
    template_name = 'flota/tipo_mantencion/detalle_tipo_mantencion.html'
    context_object_name = 'tipo'


class CrearTipoMantencion(CrearMixin, CreateView):
    model = mo.TipoMantencion
    form_class = fo.FormularioTipoMantencion
    titulo = 'Registrar tipo de mantención'
    url_listado = 'listado_tipos_mantencion'
    success_url = reverse_lazy('listado_tipos_mantencion')
    success_message = 'Tipo de mantención "%(nombre)s" creado correctamente.'


class ActualizarTipoMantencion(EditarMixin, UpdateView):
    model = mo.TipoMantencion
    form_class = fo.FormularioTipoMantencion
    titulo = 'Editar tipo de mantención'
    url_listado = 'listado_tipos_mantencion'
    success_url = reverse_lazy('listado_tipos_mantencion')
    success_message = 'Tipo de mantención "%(nombre)s" actualizado correctamente.'


class EliminarTipoMantencion(EliminarMixin, DeleteView):
    model = mo.TipoMantencion
    titulo = 'Eliminar tipo de mantención'
    url_listado = 'listado_tipos_mantencion'
    success_url = reverse_lazy('listado_tipos_mantencion')


# ---------------------------------------------------------------------------
# Mantenciones
# ---------------------------------------------------------------------------

class ListadoMantenciones(VerMixin, ListView):
    model = mo.Mantencion
    template_name = 'flota/mantencion/lista_mantenciones.html'

    def get_queryset(self):
        consulta = mo.Mantencion.objects.select_related('vehiculo', 'taller', 'tipo')
        self.filtro = fo.FiltroMantencionForm(self.request.GET or None)
        if self.filtro.is_valid():
            datos = self.filtro.cleaned_data
            if datos['vehiculo']:
                consulta = consulta.filter(vehiculo=datos['vehiculo'])
            if datos['taller']:
                consulta = consulta.filter(taller=datos['taller'])
            if datos['estado']:
                consulta = consulta.filter(estado=datos['estado'])
            if datos['desde']:
                consulta = consulta.filter(fecha_ingreso__gte=datos['desde'])
            if datos['hasta']:
                consulta = consulta.filter(fecha_ingreso__lte=datos['hasta'])
        return consulta

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto['filtro'] = self.filtro
        contexto['costo_filtrado'] = self.object_list.exclude(
            estado=mo.Mantencion.CANCELADA).aggregate(t=Sum('costo'))['t'] or 0
        return contexto


class DetalleMantencion(VerMixin, DetailView):
    model = mo.Mantencion
    template_name = 'flota/mantencion/detalle_mantencion.html'
    context_object_name = 'mantencion'


class CrearMantencion(CrearMixin, CreateView):
    model = mo.Mantencion
    form_class = fo.FormularioMantencion
    titulo = 'Registrar mantención'
    url_listado = 'listado_mantenciones'
    success_url = reverse_lazy('listado_mantenciones')
    success_message = 'Mantención registrada correctamente.'

    def get_initial(self):
        # Permite abrir el formulario con el vehículo preseleccionado: ?vehiculo=<id>
        inicial = super().get_initial()
        if self.request.GET.get('vehiculo'):
            inicial['vehiculo'] = self.request.GET['vehiculo']
        return inicial


class ActualizarMantencion(EditarMixin, UpdateView):
    model = mo.Mantencion
    form_class = fo.FormularioMantencion
    titulo = 'Editar mantención'
    url_listado = 'listado_mantenciones'
    success_url = reverse_lazy('listado_mantenciones')
    success_message = 'Mantención actualizada correctamente.'


class EliminarMantencion(EliminarMixin, DeleteView):
    model = mo.Mantencion
    titulo = 'Eliminar mantención'
    url_listado = 'listado_mantenciones'
    success_url = reverse_lazy('listado_mantenciones')


# ---------------------------------------------------------------------------
# Asignaciones vehículo - conductor
# ---------------------------------------------------------------------------

class ListadoAsignaciones(VerMixin, ListView):
    model = mo.Asignacion
    template_name = 'flota/asignacion/lista_asignaciones.html'

    def get_queryset(self):
        return mo.Asignacion.objects.select_related('vehiculo', 'conductor')


class DetalleAsignacion(VerMixin, DetailView):
    model = mo.Asignacion
    template_name = 'flota/asignacion/detalle_asignacion.html'
    context_object_name = 'asignacion'


class CrearAsignacion(CrearMixin, CreateView):
    model = mo.Asignacion
    form_class = fo.FormularioAsignacion
    titulo = 'Asignar vehículo a conductor'
    url_listado = 'listado_asignaciones'
    success_url = reverse_lazy('listado_asignaciones')
    success_message = 'Asignación registrada correctamente.'

    def get_initial(self):
        inicial = super().get_initial()
        if self.request.GET.get('vehiculo'):
            inicial['vehiculo'] = self.request.GET['vehiculo']
        return inicial


class ActualizarAsignacion(EditarMixin, UpdateView):
    model = mo.Asignacion
    form_class = fo.FormularioAsignacion
    titulo = 'Editar / cerrar asignación'
    url_listado = 'listado_asignaciones'
    success_url = reverse_lazy('listado_asignaciones')
    success_message = 'Asignación actualizada correctamente.'


class EliminarAsignacion(EliminarMixin, DeleteView):
    model = mo.Asignacion
    titulo = 'Eliminar asignación'
    url_listado = 'listado_asignaciones'
    success_url = reverse_lazy('listado_asignaciones')


# ---------------------------------------------------------------------------
# Incidentes
# ---------------------------------------------------------------------------

class ListadoIncidentes(VerMixin, ListView):
    model = mo.Incidente
    template_name = 'flota/incidente/lista_incidentes.html'

    def get_queryset(self):
        return mo.Incidente.objects.select_related('vehiculo', 'conductor')


class DetalleIncidente(VerMixin, DetailView):
    model = mo.Incidente
    template_name = 'flota/incidente/detalle_incidente.html'
    context_object_name = 'incidente'


class CrearIncidente(CrearMixin, CreateView):
    model = mo.Incidente
    form_class = fo.FormularioIncidente
    titulo = 'Registrar incidente'
    url_listado = 'listado_incidentes'
    success_url = reverse_lazy('listado_incidentes')
    success_message = 'Incidente registrado correctamente.'


class ActualizarIncidente(EditarMixin, UpdateView):
    model = mo.Incidente
    form_class = fo.FormularioIncidente
    titulo = 'Editar incidente'
    url_listado = 'listado_incidentes'
    success_url = reverse_lazy('listado_incidentes')
    success_message = 'Incidente actualizado correctamente.'


class EliminarIncidente(EliminarMixin, DeleteView):
    model = mo.Incidente
    titulo = 'Eliminar incidente'
    url_listado = 'listado_incidentes'
    success_url = reverse_lazy('listado_incidentes')


# ---------------------------------------------------------------------------
# Historial de estados (auditoría): sólo lectura, ver justificación en README
# ---------------------------------------------------------------------------

class ListadoHistorial(VerMixin, ListView):
    model = mo.HistorialEstado
    template_name = 'flota/historial/lista_historial.html'

    def get_queryset(self):
        return mo.HistorialEstado.objects.select_related('vehiculo', 'usuario')


class DetalleHistorial(VerMixin, DetailView):
    model = mo.HistorialEstado
    template_name = 'flota/historial/detalle_historial.html'
    context_object_name = 'registro'


# ---------------------------------------------------------------------------
# Sesión del usuario: datos de la sesión, grupos y permisos efectivos
# ---------------------------------------------------------------------------

class MiSesion(LoginRequiredMixin, TemplateView):
    """Muestra la información de la sesión actual (sólo usuarios autenticados)."""
    template_name = 'flota/mi_sesion.html'

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        sesion = self.request.session
        usuario = self.request.user
        contexto['grupos'] = usuario.groups.all()
        contexto['permisos'] = sorted(usuario.get_all_permissions())
        contexto['sesion_clave'] = (sesion.session_key or '')[:8]
        contexto['sesion_expira'] = sesion.get_expiry_date()
        contexto['sesion_segundos'] = sesion.get_expiry_age()
        contexto['expira_al_cerrar'] = sesion.get_expire_at_browser_close()
        contexto['ultimo_ingreso'] = usuario.last_login
        return contexto
