from django import forms

from . import models as mo
from .validadores import normalizar_rut

OPCION_VACIA = '-- Selecciona una opción --'


def fecha(placeholder='DD/MM/AAAA'):
    """Widget de fecha HTML5. El formato ISO es necesario para que <input type=date> muestre el valor al editar."""
    return forms.DateInput(format='%Y-%m-%d', attrs={
        'class': 'form-control',
        'type': 'date',
        'placeholder': placeholder,
    })


def seleccion():
    return forms.Select(attrs={'class': 'form-select'})


def check():
    return forms.CheckboxInput(attrs={'class': 'form-check-input', 'role': 'switch'})


class OpcionVaciaMixin:
    """Muestra "-- Selecciona una opción --" en los campos con choices obligatorios."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            if isinstance(campo, forms.TypedChoiceField) and campo.choices and campo.choices[0][0] == '':
                campo.choices = [('', OPCION_VACIA)] + list(campo.choices)[1:]


class FormularioTipoVehiculo(forms.ModelForm):
    class Meta:
        model = mo.TipoVehiculo
        fields = ['nombre', 'capacidad_carga_kg', 'descripcion', 'habilitado']
        widgets = {
            'nombre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: Camioneta, Camión 3/4, Furgón...',
                'maxlength': 50,
                'autofocus': True,
            }),
            'capacidad_carga_kg': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: 1000',
                'min': 0,
                'step': 50,
            }),
            'descripcion': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Uso principal de este tipo de vehículo...',
                'rows': 3,
            }),
            'habilitado': check(),
        }


class FormularioTipoMantencion(OpcionVaciaMixin, forms.ModelForm):
    class Meta:
        model = mo.TipoMantencion
        fields = ['nombre', 'categoria', 'frecuencia_km', 'descripcion', 'habilitado']
        widgets = {
            'nombre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: Cambio de aceite y filtros',
                'maxlength': 80,
                'autofocus': True,
            }),
            'categoria': seleccion(),
            'frecuencia_km': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: 10000',
                'min': 0,
                'step': 500,
            }),
            'descripcion': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Detalle de los trabajos que incluye...',
                'rows': 3,
            }),
            'habilitado': check(),
        }


class FormularioConductor(OpcionVaciaMixin, forms.ModelForm):
    class Meta:
        model = mo.Conductor
        fields = ['rut', 'nombres', 'apellidos', 'email', 'telefono',
                  'clase_licencia', 'vencimiento_licencia', 'fecha_ingreso', 'habilitado']
        widgets = {
            'rut': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '12345678-9',
                'maxlength': 12,
                'autofocus': True,
            }),
            'nombres': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombres del conductor...',
            }),
            'apellidos': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Apellidos del conductor...',
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'conductor@empresa.cl',
            }),
            'telefono': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '+56912345678',
                'type': 'tel',
            }),
            'clase_licencia': seleccion(),
            'vencimiento_licencia': fecha(),
            'fecha_ingreso': fecha(),
            'habilitado': check(),
        }

    def clean_rut(self):
        return normalizar_rut(self.cleaned_data['rut'])


class FormularioTaller(forms.ModelForm):
    class Meta:
        model = mo.Taller
        fields = ['rut', 'nombre', 'especialidad', 'direccion', 'comuna',
                  'telefono', 'email', 'habilitado']
        widgets = {
            'rut': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '76123456-7',
                'maxlength': 12,
                'autofocus': True,
            }),
            'nombre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre del taller...',
            }),
            'especialidad': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: Mecánica general, frenos, electricidad...',
            }),
            'direccion': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Calle y número...',
            }),
            'comuna': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Comuna...',
            }),
            'telefono': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '+56221234567',
                'type': 'tel',
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'contacto@taller.cl',
            }),
            'habilitado': check(),
        }

    def clean_rut(self):
        return normalizar_rut(self.cleaned_data['rut'])


class FormularioVehiculo(forms.ModelForm):
    class Meta:
        model = mo.Vehiculo
        # "estado" no se expone: lo calcula el sistema a partir de asignaciones,
        # mantenciones e incidentes, y cada cambio queda en el historial.
        fields = ['patente', 'tipo', 'marca', 'modelo', 'anio', 'color',
                  'kilometraje', 'vencimiento_revision_tecnica', 'habilitado']
        widgets = {
            'patente': forms.TextInput(attrs={
                'class': 'form-control text-uppercase',
                'placeholder': 'ABCD12',
                'maxlength': 6,
                'autofocus': True,
            }),
            'tipo': seleccion(),
            'marca': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: Toyota',
            }),
            'modelo': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: Hilux',
            }),
            'anio': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: 2022',
                'min': 1980,
            }),
            'color': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: Blanco',
            }),
            'kilometraje': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Kilometraje actual',
                'min': 0,
            }),
            'vencimiento_revision_tecnica': fecha(),
            'habilitado': check(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['tipo'].empty_label = OPCION_VACIA
        self.fields['tipo'].queryset = mo.TipoVehiculo.objects.filter(habilitado=True)

    def clean_patente(self):
        return self.cleaned_data['patente'].upper().replace('-', '').replace(' ', '')

    def clean_kilometraje(self):
        km = self.cleaned_data['kilometraje']
        if self.instance.pk and km < self.instance.kilometraje:
            raise forms.ValidationError(
                f'El kilometraje no puede disminuir (actual: {self.instance.kilometraje} km).')
        return km


class FormularioAsignacion(forms.ModelForm):
    class Meta:
        model = mo.Asignacion
        fields = ['vehiculo', 'conductor', 'fecha_inicio', 'kilometraje_inicial',
                  'fecha_fin', 'kilometraje_final', 'observaciones']
        widgets = {
            'vehiculo': seleccion(),
            'conductor': seleccion(),
            'fecha_inicio': fecha(),
            'kilometraje_inicial': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Kilometraje al entregar el vehículo',
                'min': 0,
            }),
            'fecha_fin': fecha(),
            'kilometraje_final': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Kilometraje al devolver el vehículo',
                'min': 0,
            }),
            'observaciones': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Ruta, faena, condiciones de entrega...',
                'rows': 3,
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['vehiculo'].empty_label = OPCION_VACIA
        self.fields['conductor'].empty_label = OPCION_VACIA
        self.fields['vehiculo'].queryset = mo.Vehiculo.objects.filter(habilitado=True)
        self.fields['conductor'].queryset = mo.Conductor.objects.filter(habilitado=True)
        if self.instance.pk:
            # Una asignación existente no cambia de vehículo ni conductor; sólo se cierra.
            self.fields['vehiculo'].disabled = True
            self.fields['conductor'].disabled = True
            self.fields['vehiculo'].queryset = mo.Vehiculo.objects.all()
            self.fields['conductor'].queryset = mo.Conductor.objects.all()


class FormularioMantencion(OpcionVaciaMixin, forms.ModelForm):
    class Meta:
        model = mo.Mantencion
        fields = ['vehiculo', 'taller', 'tipo', 'estado', 'fecha_ingreso',
                  'fecha_salida', 'kilometraje', 'costo', 'descripcion']
        widgets = {
            'vehiculo': seleccion(),
            'taller': seleccion(),
            'tipo': seleccion(),
            'estado': seleccion(),
            'fecha_ingreso': fecha(),
            'fecha_salida': fecha(),
            'kilometraje': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Kilometraje al ingresar al taller',
                'min': 0,
            }),
            'costo': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Monto en pesos',
                'min': 0,
                'step': 1000,
            }),
            'descripcion': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Diagnóstico, repuestos utilizados, trabajos realizados...',
                'rows': 4,
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in ('vehiculo', 'taller', 'tipo'):
            self.fields[campo].empty_label = OPCION_VACIA
        if not self.instance.pk:
            self.fields['vehiculo'].queryset = mo.Vehiculo.objects.filter(habilitado=True)
            self.fields['taller'].queryset = mo.Taller.objects.filter(habilitado=True)
            self.fields['tipo'].queryset = mo.TipoMantencion.objects.filter(habilitado=True)
        else:
            self.fields['vehiculo'].disabled = True


class FormularioIncidente(OpcionVaciaMixin, forms.ModelForm):
    class Meta:
        model = mo.Incidente
        fields = ['vehiculo', 'conductor', 'tipo', 'gravedad', 'fecha', 'lugar',
                  'descripcion', 'resuelto', 'fecha_resolucion']
        widgets = {
            'vehiculo': seleccion(),
            'conductor': seleccion(),
            'tipo': seleccion(),
            'gravedad': seleccion(),
            'fecha': fecha(),
            'lugar': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: Ruta 5 Sur km 120',
            }),
            'descripcion': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Describa lo ocurrido...',
                'rows': 4,
            }),
            'resuelto': check(),
            'fecha_resolucion': fecha(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['vehiculo'].empty_label = OPCION_VACIA
        self.fields['conductor'].empty_label = '-- Sin conductor --'
        if self.instance.pk:
            self.fields['vehiculo'].disabled = True


class FiltroVehiculoForm(forms.Form):
    """Formulario de búsqueda (GET) para el listado de vehículos."""
    q = forms.CharField(required=False, widget=forms.TextInput(attrs={
        'class': 'form-control', 'placeholder': 'Patente, marca o modelo...'}))
    estado = forms.ChoiceField(required=False, choices=[('', 'Todos los estados')] + mo.Vehiculo.ESTADOS,
                               widget=forms.Select(attrs={'class': 'form-select'}))
    tipo = forms.ModelChoiceField(required=False, queryset=mo.TipoVehiculo.objects.all(),
                                  empty_label='Todos los tipos',
                                  widget=forms.Select(attrs={'class': 'form-select'}))


class FiltroMantencionForm(forms.Form):
    """Formulario de búsqueda (GET) para el listado de mantenciones."""
    vehiculo = forms.ModelChoiceField(required=False, queryset=mo.Vehiculo.objects.all(),
                                      empty_label='Todos los vehículos',
                                      widget=forms.Select(attrs={'class': 'form-select'}))
    taller = forms.ModelChoiceField(required=False, queryset=mo.Taller.objects.all(),
                                    empty_label='Todos los talleres',
                                    widget=forms.Select(attrs={'class': 'form-select'}))
    estado = forms.ChoiceField(required=False, choices=[('', 'Todos los estados')] + mo.Mantencion.ESTADOS,
                               widget=forms.Select(attrs={'class': 'form-select'}))
    desde = forms.DateField(required=False, widget=fecha())
    hasta = forms.DateField(required=False, widget=fecha())
