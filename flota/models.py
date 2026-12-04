from datetime import date

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models

from .validadores import (normalizar_rut, validar_anio, validar_patente, validar_rut,
                          validar_telefono)


# ---------------------------------------------------------------------------
# Catálogos
# ---------------------------------------------------------------------------

class TipoVehiculo(models.Model):
    nombre = models.CharField('Nombre', max_length=50, unique=True)
    descripcion = models.TextField('Descripción', blank=True)
    capacidad_carga_kg = models.PositiveIntegerField(
        'Capacidad de carga (kg)', null=True, blank=True)
    habilitado = models.BooleanField('Habilitado', default=True)
    created_at = models.DateTimeField('Fecha creación', auto_now_add=True)
    updated_at = models.DateTimeField('Fecha actualización', auto_now=True)

    class Meta:
        verbose_name = 'Tipo de vehículo'
        verbose_name_plural = 'Tipos de vehículo'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class TipoMantencion(models.Model):
    PREVENTIVA = 'PREVENTIVA'
    CORRECTIVA = 'CORRECTIVA'
    CATEGORIAS = [
        (PREVENTIVA, 'Preventiva'),
        (CORRECTIVA, 'Correctiva'),
    ]

    nombre = models.CharField('Nombre', max_length=80, unique=True)
    categoria = models.CharField('Categoría', max_length=12, choices=CATEGORIAS, default=PREVENTIVA)
    descripcion = models.TextField('Descripción', blank=True)
    frecuencia_km = models.PositiveIntegerField(
        'Frecuencia (km)', null=True, blank=True,
        help_text='Cada cuántos kilómetros se recomienda realizarla.')
    habilitado = models.BooleanField('Habilitado', default=True)
    created_at = models.DateTimeField('Fecha creación', auto_now_add=True)
    updated_at = models.DateTimeField('Fecha actualización', auto_now=True)

    class Meta:
        verbose_name = 'Tipo de mantención'
        verbose_name_plural = 'Tipos de mantención'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


# ---------------------------------------------------------------------------
# Actores
# ---------------------------------------------------------------------------

class Conductor(models.Model):
    CLASES_LICENCIA = [
        ('A1', 'A1 - Taxis'),
        ('A2', 'A2 - Taxis, ambulancias, transporte (hasta 17 asientos)'),
        ('A3', 'A3 - Transporte de pasajeros sin límite'),
        ('A4', 'A4 - Carga simple (más de 3.500 kg)'),
        ('A5', 'A5 - Carga articulada (más de 3.500 kg)'),
        ('B', 'B - Vehículos particulares'),
        ('C', 'C - Motocicletas'),
        ('D', 'D - Maquinaria automotriz'),
    ]

    rut = models.CharField('RUT', max_length=12, unique=True, validators=[validar_rut])
    nombres = models.CharField('Nombres', max_length=80)
    apellidos = models.CharField('Apellidos', max_length=80)
    email = models.EmailField('Correo electrónico', unique=True)
    telefono = models.CharField('Teléfono', max_length=15, validators=[validar_telefono])
    clase_licencia = models.CharField('Clase de licencia', max_length=2, choices=CLASES_LICENCIA)
    vencimiento_licencia = models.DateField('Vencimiento de licencia')
    fecha_ingreso = models.DateField('Fecha de ingreso', default=date.today)
    habilitado = models.BooleanField('Habilitado', default=True)
    created_at = models.DateTimeField('Fecha creación', auto_now_add=True)
    updated_at = models.DateTimeField('Fecha actualización', auto_now=True)

    class Meta:
        verbose_name = 'Conductor'
        verbose_name_plural = 'Conductores'
        ordering = ['apellidos', 'nombres']

    def __str__(self):
        return f'{self.nombres} {self.apellidos}'

    @property
    def licencia_vigente(self):
        return self.vencimiento_licencia >= date.today()

    def save(self, *args, **kwargs):
        self.rut = normalizar_rut(self.rut)
        super().save(*args, **kwargs)


class Taller(models.Model):
    rut = models.CharField('RUT empresa', max_length=12, unique=True, validators=[validar_rut])
    nombre = models.CharField('Nombre', max_length=100)
    especialidad = models.CharField('Especialidad', max_length=100, blank=True)
    direccion = models.CharField('Dirección', max_length=150)
    comuna = models.CharField('Comuna', max_length=60)
    telefono = models.CharField('Teléfono', max_length=15, validators=[validar_telefono])
    email = models.EmailField('Correo electrónico', blank=True)
    habilitado = models.BooleanField('Habilitado', default=True)
    created_at = models.DateTimeField('Fecha creación', auto_now_add=True)
    updated_at = models.DateTimeField('Fecha actualización', auto_now=True)

    class Meta:
        verbose_name = 'Taller'
        verbose_name_plural = 'Talleres'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre

    def save(self, *args, **kwargs):
        self.rut = normalizar_rut(self.rut)
        super().save(*args, **kwargs)


# ---------------------------------------------------------------------------
# Vehículo y su estado
# ---------------------------------------------------------------------------

class Vehiculo(models.Model):
    DISPONIBLE = 'DISPONIBLE'
    ASIGNADO = 'ASIGNADO'
    EN_MANTENCION = 'EN_MANTENCION'
    FUERA_SERVICIO = 'FUERA_SERVICIO'
    ESTADOS = [
        (DISPONIBLE, 'Disponible'),
        (ASIGNADO, 'Asignado'),
        (EN_MANTENCION, 'En mantención'),
        (FUERA_SERVICIO, 'Fuera de servicio'),
    ]

    patente = models.CharField('Patente', max_length=6, unique=True, validators=[validar_patente])
    marca = models.CharField('Marca', max_length=50)
    modelo = models.CharField('Modelo', max_length=50)
    anio = models.PositiveIntegerField(
        'Año', validators=[MinValueValidator(1980), validar_anio])
    color = models.CharField('Color', max_length=30, blank=True)
    tipo = models.ForeignKey(TipoVehiculo, on_delete=models.PROTECT,
                             related_name='vehiculos', verbose_name='Tipo de vehículo')
    kilometraje = models.PositiveIntegerField('Kilometraje actual', default=0)
    vencimiento_revision_tecnica = models.DateField(
        'Vencimiento revisión técnica', null=True, blank=True)
    estado = models.CharField('Estado', max_length=15, choices=ESTADOS,
                              default=DISPONIBLE, editable=False)
    habilitado = models.BooleanField('Habilitado', default=True)
    created_at = models.DateTimeField('Fecha creación', auto_now_add=True)
    updated_at = models.DateTimeField('Fecha actualización', auto_now=True)

    class Meta:
        verbose_name = 'Vehículo'
        verbose_name_plural = 'Vehículos'
        ordering = ['patente']

    def __str__(self):
        return f'{self.patente} - {self.marca} {self.modelo}'

    def save(self, *args, **kwargs):
        self.patente = (self.patente or '').upper().replace('-', '').replace(' ', '')
        es_nuevo = self.pk is None
        super().save(*args, **kwargs)
        if es_nuevo:
            HistorialEstado.objects.create(
                vehiculo=self,
                estado_anterior='',
                estado_nuevo=self.estado,
                motivo='Registro inicial del vehículo en la flota.',
                usuario=getattr(self, '_usuario', None),
            )

    @property
    def asignacion_activa(self):
        return self.asignaciones.filter(fecha_fin__isnull=True).select_related('conductor').first()

    def calcular_estado(self):
        """El estado se deriva de los eventos registrados (no se edita a mano)."""
        if self.incidentes.filter(gravedad=Incidente.GRAVE, resuelto=False).exists():
            return self.FUERA_SERVICIO
        if self.mantenciones.filter(estado=Mantencion.EN_PROCESO).exists():
            return self.EN_MANTENCION
        if self.asignaciones.filter(fecha_fin__isnull=True).exists():
            return self.ASIGNADO
        return self.DISPONIBLE

    def recalcular_estado(self, motivo, usuario=None):
        """Recalcula el estado y, si cambia, lo deja registrado en el historial."""
        nuevo = self.calcular_estado()
        if nuevo == self.estado:
            return False
        anterior = self.estado
        self.estado = nuevo
        super().save(update_fields=['estado', 'updated_at'])
        HistorialEstado.objects.create(
            vehiculo=self,
            estado_anterior=anterior,
            estado_nuevo=nuevo,
            motivo=motivo,
            usuario=usuario,
        )
        return True

    def actualizar_kilometraje(self, kilometraje):
        if kilometraje and kilometraje > self.kilometraje:
            self.kilometraje = kilometraje
            super().save(update_fields=['kilometraje', 'updated_at'])


class HistorialEstado(models.Model):
    """Registro de auditoría: se genera automáticamente, nunca se edita."""
    vehiculo = models.ForeignKey(Vehiculo, on_delete=models.CASCADE,
                                 related_name='historial', verbose_name='Vehículo')
    estado_anterior = models.CharField('Estado anterior', max_length=15,
                                       choices=Vehiculo.ESTADOS, blank=True)
    estado_nuevo = models.CharField('Estado nuevo', max_length=15, choices=Vehiculo.ESTADOS)
    motivo = models.CharField('Motivo', max_length=255)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                null=True, blank=True, verbose_name='Usuario')
    fecha = models.DateTimeField('Fecha', auto_now_add=True)

    class Meta:
        verbose_name = 'Historial de estado'
        verbose_name_plural = 'Historial de estados'
        ordering = ['-fecha', '-id']

    def __str__(self):
        return f'{self.vehiculo.patente}: {self.estado_anterior or "-"} → {self.estado_nuevo}'


# ---------------------------------------------------------------------------
# Operaciones
# ---------------------------------------------------------------------------

class Asignacion(models.Model):
    vehiculo = models.ForeignKey(Vehiculo, on_delete=models.PROTECT,
                                 related_name='asignaciones', verbose_name='Vehículo')
    conductor = models.ForeignKey(Conductor, on_delete=models.PROTECT,
                                  related_name='asignaciones', verbose_name='Conductor')
    fecha_inicio = models.DateField('Fecha de inicio', default=date.today)
    fecha_fin = models.DateField('Fecha de término', null=True, blank=True,
                                 help_text='Déjela vacía mientras la asignación siga activa.')
    kilometraje_inicial = models.PositiveIntegerField('Kilometraje inicial')
    kilometraje_final = models.PositiveIntegerField('Kilometraje final', null=True, blank=True)
    observaciones = models.TextField('Observaciones', blank=True)
    created_at = models.DateTimeField('Fecha creación', auto_now_add=True)
    updated_at = models.DateTimeField('Fecha actualización', auto_now=True)

    class Meta:
        verbose_name = 'Asignación'
        verbose_name_plural = 'Asignaciones'
        ordering = ['-fecha_inicio', '-id']

    def __str__(self):
        return f'{self.vehiculo.patente} → {self.conductor}'

    @property
    def activa(self):
        return self.fecha_fin is None

    @property
    def km_recorridos(self):
        if self.kilometraje_final is None:
            return None
        return self.kilometraje_final - self.kilometraje_inicial

    def clean(self):
        errores = {}
        if self.fecha_fin and self.fecha_inicio and self.fecha_fin < self.fecha_inicio:
            errores['fecha_fin'] = 'La fecha de término no puede ser anterior a la de inicio.'
        if (self.kilometraje_final is not None and self.kilometraje_inicial is not None
                and self.kilometraje_final < self.kilometraje_inicial):
            errores['kilometraje_final'] = 'El kilometraje final no puede ser menor al inicial.'
        if self.fecha_fin and self.kilometraje_final is None:
            errores['kilometraje_final'] = 'Indique el kilometraje final al cerrar la asignación.'

        if self.conductor_id:
            if not self.conductor.habilitado:
                errores['conductor'] = 'El conductor está deshabilitado.'
            elif self.fecha_inicio and self.conductor.vencimiento_licencia < self.fecha_inicio:
                errores['conductor'] = 'La licencia del conductor está vencida para la fecha de inicio.'

        if self.vehiculo_id and self.activa:
            if not self.vehiculo.habilitado:
                errores['vehiculo'] = 'El vehículo está deshabilitado.'
            elif self.vehiculo.estado in (Vehiculo.EN_MANTENCION, Vehiculo.FUERA_SERVICIO) and not self.pk:
                errores['vehiculo'] = (f'El vehículo se encuentra '
                                       f'"{self.vehiculo.get_estado_display()}" y no puede asignarse.')
            elif (Asignacion.objects.filter(vehiculo_id=self.vehiculo_id, fecha_fin__isnull=True)
                  .exclude(pk=self.pk).exists()):
                errores['vehiculo'] = 'El vehículo ya tiene una asignación activa.'

        if self.conductor_id and self.activa:
            if (Asignacion.objects.filter(conductor_id=self.conductor_id, fecha_fin__isnull=True)
                    .exclude(pk=self.pk).exists()):
                errores['conductor'] = 'El conductor ya tiene otro vehículo asignado.'

        if errores:
            raise ValidationError(errores)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        usuario = getattr(self, '_usuario', None)
        self.vehiculo.actualizar_kilometraje(self.kilometraje_final)
        if self.activa:
            motivo = f'Asignación #{self.pk}: vehículo entregado a {self.conductor}.'
        else:
            motivo = f'Asignación #{self.pk} cerrada: {self.conductor} devolvió el vehículo.'
        self.vehiculo.recalcular_estado(motivo, usuario)

    def delete(self, *args, **kwargs):
        vehiculo, pk = self.vehiculo, self.pk
        resultado = super().delete(*args, **kwargs)
        vehiculo.recalcular_estado(f'Asignación #{pk} eliminada.', getattr(self, '_usuario', None))
        return resultado


class Mantencion(models.Model):
    PROGRAMADA = 'PROGRAMADA'
    EN_PROCESO = 'EN_PROCESO'
    FINALIZADA = 'FINALIZADA'
    CANCELADA = 'CANCELADA'
    ESTADOS = [
        (PROGRAMADA, 'Programada'),
        (EN_PROCESO, 'En proceso'),
        (FINALIZADA, 'Finalizada'),
        (CANCELADA, 'Cancelada'),
    ]

    vehiculo = models.ForeignKey(Vehiculo, on_delete=models.PROTECT,
                                 related_name='mantenciones', verbose_name='Vehículo')
    taller = models.ForeignKey(Taller, on_delete=models.PROTECT,
                               related_name='mantenciones', verbose_name='Taller')
    tipo = models.ForeignKey(TipoMantencion, on_delete=models.PROTECT,
                             related_name='mantenciones', verbose_name='Tipo de mantención')
    estado = models.CharField('Estado', max_length=12, choices=ESTADOS, default=PROGRAMADA)
    fecha_ingreso = models.DateField('Fecha de ingreso', default=date.today)
    fecha_salida = models.DateField('Fecha de salida', null=True, blank=True)
    kilometraje = models.PositiveIntegerField('Kilometraje al ingreso')
    costo = models.PositiveIntegerField('Costo ($)', default=0)
    descripcion = models.TextField('Trabajo realizado / observaciones', blank=True)
    created_at = models.DateTimeField('Fecha creación', auto_now_add=True)
    updated_at = models.DateTimeField('Fecha actualización', auto_now=True)

    class Meta:
        verbose_name = 'Mantención'
        verbose_name_plural = 'Mantenciones'
        ordering = ['-fecha_ingreso', '-id']

    def __str__(self):
        return f'#{self.pk} {self.tipo} - {self.vehiculo.patente}'

    def clean(self):
        errores = {}
        if self.fecha_salida and self.fecha_ingreso and self.fecha_salida < self.fecha_ingreso:
            errores['fecha_salida'] = 'La fecha de salida no puede ser anterior a la de ingreso.'
        if self.estado == self.FINALIZADA and not self.fecha_salida:
            errores['fecha_salida'] = 'Una mantención finalizada debe tener fecha de salida.'
        if self.estado in (self.PROGRAMADA, self.EN_PROCESO) and self.fecha_salida:
            errores['fecha_salida'] = 'Sólo las mantenciones finalizadas o canceladas tienen fecha de salida.'
        if self.taller_id and not self.taller.habilitado and not self.pk:
            errores['taller'] = 'El taller seleccionado está deshabilitado.'
        if self.vehiculo_id:
            if (not self.pk and self.kilometraje is not None
                    and self.kilometraje < self.vehiculo.kilometraje):
                errores['kilometraje'] = (f'El kilometraje no puede ser menor al actual del vehículo '
                                          f'({self.vehiculo.kilometraje} km).')
            if (self.estado == self.EN_PROCESO and
                    Mantencion.objects.filter(vehiculo_id=self.vehiculo_id, estado=self.EN_PROCESO)
                    .exclude(pk=self.pk).exists()):
                errores['estado'] = 'El vehículo ya tiene otra mantención en proceso.'
        if errores:
            raise ValidationError(errores)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        usuario = getattr(self, '_usuario', None)
        self.vehiculo.actualizar_kilometraje(self.kilometraje)
        motivos = {
            self.PROGRAMADA: f'Mantención #{self.pk} programada en {self.taller}.',
            self.EN_PROCESO: f'Mantención #{self.pk} ({self.tipo}) iniciada en {self.taller}.',
            self.FINALIZADA: f'Mantención #{self.pk} ({self.tipo}) finalizada en {self.taller}.',
            self.CANCELADA: f'Mantención #{self.pk} cancelada.',
        }
        self.vehiculo.recalcular_estado(motivos[self.estado], usuario)

    def delete(self, *args, **kwargs):
        vehiculo, pk = self.vehiculo, self.pk
        resultado = super().delete(*args, **kwargs)
        vehiculo.recalcular_estado(f'Mantención #{pk} eliminada.', getattr(self, '_usuario', None))
        return resultado


class Incidente(models.Model):
    """Situaciones excepcionales: accidentes, fallas, multas, robos, etc."""
    TIPOS = [
        ('ACCIDENTE', 'Accidente'),
        ('FALLA', 'Falla mecánica en ruta'),
        ('MULTA', 'Multa / infracción'),
        ('ROBO', 'Robo o daño'),
        ('OTRO', 'Otro'),
    ]
    LEVE = 'LEVE'
    MODERADA = 'MODERADA'
    GRAVE = 'GRAVE'
    GRAVEDADES = [
        (LEVE, 'Leve'),
        (MODERADA, 'Moderada'),
        (GRAVE, 'Grave (deja el vehículo fuera de servicio)'),
    ]

    vehiculo = models.ForeignKey(Vehiculo, on_delete=models.PROTECT,
                                 related_name='incidentes', verbose_name='Vehículo')
    conductor = models.ForeignKey(Conductor, on_delete=models.PROTECT, null=True, blank=True,
                                  related_name='incidentes', verbose_name='Conductor')
    tipo = models.CharField('Tipo', max_length=10, choices=TIPOS)
    gravedad = models.CharField('Gravedad', max_length=10, choices=GRAVEDADES, default=LEVE)
    fecha = models.DateField('Fecha del incidente', default=date.today)
    lugar = models.CharField('Lugar', max_length=150, blank=True)
    descripcion = models.TextField('Descripción')
    resuelto = models.BooleanField('Resuelto', default=False)
    fecha_resolucion = models.DateField('Fecha de resolución', null=True, blank=True)
    created_at = models.DateTimeField('Fecha creación', auto_now_add=True)
    updated_at = models.DateTimeField('Fecha actualización', auto_now=True)

    class Meta:
        verbose_name = 'Incidente'
        verbose_name_plural = 'Incidentes'
        ordering = ['-fecha', '-id']

    def __str__(self):
        return f'#{self.pk} {self.get_tipo_display()} - {self.vehiculo.patente}'

    def clean(self):
        errores = {}
        if self.fecha and self.fecha > date.today():
            errores['fecha'] = 'La fecha del incidente no puede ser futura.'
        if self.resuelto and not self.fecha_resolucion:
            errores['fecha_resolucion'] = 'Indique la fecha en que se resolvió el incidente.'
        if not self.resuelto and self.fecha_resolucion:
            errores['fecha_resolucion'] = 'Marque el incidente como resuelto o deje la fecha vacía.'
        if self.fecha_resolucion and self.fecha and self.fecha_resolucion < self.fecha:
            errores['fecha_resolucion'] = 'La resolución no puede ser anterior al incidente.'
        if errores:
            raise ValidationError(errores)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.resuelto:
            motivo = f'Incidente #{self.pk} ({self.get_tipo_display()}) resuelto.'
        else:
            motivo = f'Incidente #{self.pk} ({self.get_tipo_display()}, {self.gravedad.lower()}) registrado.'
        self.vehiculo.recalcular_estado(motivo, getattr(self, '_usuario', None))

    def delete(self, *args, **kwargs):
        vehiculo, pk = self.vehiculo, self.pk
        resultado = super().delete(*args, **kwargs)
        vehiculo.recalcular_estado(f'Incidente #{pk} eliminado.', getattr(self, '_usuario', None))
        return resultado
