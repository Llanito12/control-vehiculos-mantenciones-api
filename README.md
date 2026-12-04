# FlotaControl · Control de Vehículos y Mantenciones

**Proyecto 11 · Programación Backend · INACAP 2026 · Evaluación N° 3 (CRUD con vistas basadas en clases)**

Sistema web en Django para que una empresa con flota centralice la gestión de vehículos, conductores, talleres, mantenciones e incidentes. Guarda un historial consistente y auditable de cada cambio de estado de los vehículos.

El proyecto es acumulativo e incluye:

- **Evaluaciones anteriores:** modelo de datos, migraciones, API REST (serializers, ViewSets y Router), configuración por variables de entorno (`.env`) y scripts SQL.
- **Esta evaluación:** CRUD web completo con vistas basadas en clases (`ListView`, `DetailView`, `CreateView`, `UpdateView`, `DeleteView`), formularios `ModelForm` con widgets en `forms.py` y navegación entre pantallas.

---

## 1. Tecnologías

| Componente | Versión |
|---|---|
| Python | 3.13+ |
| Django | 6.1 |
| Django REST Framework | 3.18 |
| MySQL / MariaDB (WAMP) | 8.x / 11.x |
| mysqlclient · python-decouple | 2.3 · 3.8 |
| Bootstrap (Bootswatch Superhero) · DataTables · jQuery | 5.3 · 2.x · 4.0 |

## 2. Estructura del proyecto

```
llanosproyecto/
├── drf/                    # Motor Django: settings.py (lee .env) y urls.py principal
├── flota/                  # Aplicación
│   ├── models.py           # Modelo de datos y reglas de negocio
│   ├── validadores.py      # Validación de RUT, patente, teléfono y año
│   ├── forms.py            # TODOS los formularios (ModelForm + widgets)
│   ├── views.py            # Vistas CBV del CRUD web + vista pública + panel
│   ├── serializer.py       # Serializers de la API REST
│   ├── view_sets.py        # ViewSets de la API REST
│   ├── urls.py             # Rutas del CRUD web y Router de la API
│   ├── admin.py            # Registro en el administrador de Django
│   ├── tests.py            # Pruebas automatizadas
│   ├── fixtures/           # Datos iniciales (JSON)
│   └── templates/          # base.html, bienvenida.html, login y plantillas por entidad
├── static/                 # Bootstrap, DataTables, jQuery
├── sql/
│   ├── 01_crear_base_datos.sql
│   └── 02_crear_usuario.sql
├── .env.example            # Plantilla de variables de entorno
├── requirements.txt
└── README.md
```

## 3. Modelo de datos

| Entidad | Descripción | Relaciones |
|---|---|---|
| `TipoVehiculo` | Catálogo: automóvil, camioneta, furgón, camión… | 1 → N `Vehiculo` |
| `TipoMantencion` | Catálogo de trabajos (preventiva / correctiva, frecuencia en km) | 1 → N `Mantencion` |
| `Vehiculo` | Patente, marca, modelo, año, kilometraje, revisión técnica, **estado** | N → 1 `TipoVehiculo` |
| `Conductor` | RUT, datos de contacto, clase y vencimiento de licencia | — |
| `Taller` | Talleres en convenio (RUT, dirección, especialidad) | — |
| `Asignacion` | Entrega de un vehículo a un conductor (inicio/fin, km inicial/final) | N → 1 `Vehiculo`, N → 1 `Conductor` |
| `Mantencion` | Ingreso de un vehículo a un taller (estado, fechas, km, costo) | N → 1 `Vehiculo`, `Taller`, `TipoMantencion` |
| `Incidente` | Situaciones excepcionales: accidentes, fallas, multas, robos | N → 1 `Vehiculo`, N → 1 `Conductor` (opcional) |
| `HistorialEstado` | **Auditoría**: cada cambio de estado de un vehículo, con motivo y usuario | N → 1 `Vehiculo`, N → 1 `User` |

Las llaves foráneas usan `on_delete=PROTECT`: no se puede eliminar, por ejemplo, un vehículo que tiene mantenciones. La pantalla de eliminación muestra un aviso con los registros asociados y sugiere deshabilitar el registro (campo `habilitado`) para conservar los datos históricos.

### Reglas de negocio (validadas en `Model.clean()`, por lo que aplican al CRUD web y a la API)

- **RUT** chileno con dígito verificador válido (conductores y talleres).
- **Patente** con formato `AB1234` o `ABCD12`. Se guarda en mayúsculas.
- El **kilometraje** de un vehículo nunca disminuye.
- **Asignación:** sólo con un conductor habilitado y con licencia vigente. El vehículo no puede estar en mantención ni fuera de servicio. Un vehículo o un conductor sólo puede tener una asignación activa a la vez. La fecha y el kilometraje finales no pueden ser menores que los iniciales.
- **Mantención:** la fecha de salida no puede ser anterior a la de ingreso. Si está finalizada debe tener fecha de salida. Un vehículo no puede tener dos mantenciones en proceso.
- **Incidente:** no puede tener fecha futura. Si está resuelto debe tener fecha de resolución.

### Estado del vehículo y auditoría

El estado del vehículo **no se edita a mano**: el sistema lo calcula a partir de los eventos registrados, en este orden de prioridad:

1. Incidente **grave** sin resolver → `FUERA DE SERVICIO`
2. Mantención **en proceso** → `EN MANTENCIÓN`
3. Asignación **activa** → `ASIGNADO`
4. En cualquier otro caso → `DISPONIBLE`

Cada vez que el estado cambia, el sistema crea automáticamente un registro en `HistorialEstado`, con el estado anterior, el nuevo, el motivo (por ejemplo, *"Mantención #3 (Cambio de aceite) iniciada en Automotriz Los Andes"*), la fecha y el usuario que lo provocó.

## 4. Instalación y ejecución

> Ejecutar en una terminal PowerShell, ubicada en la carpeta del proyecto.

1. **Crear y activar el ambiente virtual**
   ```
   python -m venv venv
   .\venv\Scripts\Activate
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```
2. **Base de datos.** Iniciar MySQL (WAMP) y ejecutar como `root`, en este orden:
   - `sql/01_crear_base_datos.sql`: crea la base `control_flota`.
   - `sql/02_crear_usuario.sql`: crea el usuario `flota_user` con permisos sólo sobre esa base.
3. **Variables de entorno.** Copiar `.env.example` como `.env` y completar los valores (la contraseña debe coincidir con la del script SQL):
   ```
   SECRET_KEY='...'
   DEBUG=True
   ALLOWED_HOSTS=localhost,127.0.0.1
   DB_ENGINE=django.db.backends.mysql
   DB_NAME=control_flota
   DB_USER=flota_user
   DB_PASSWORD=...
   DB_HOST=localhost
   DB_PORT=3306
   ```
   > `settings.py` fuerza el motor **InnoDB** en la conexión: WAMP trae MyISAM por defecto, que no admite llaves foráneas reales y provoca el error *"Specified key was too long"* al migrar.

4. **Migraciones y datos iniciales**
   ```
   python manage.py migrate
   python manage.py loaddata 01_tipos_vehiculo 02_tipos_mantencion 03_talleres 04_conductores 05_vehiculos 06_historial_inicial
   python manage.py createsuperuser
   ```
5. **Levantar el servidor**
   ```
   python manage.py runserver
   ```
   Abrir http://127.0.0.1:8000/

6. **Pruebas automatizadas** (opcional, 15 pruebas)
   ```
   python manage.py test flota
   ```

## 5. Perfiles de acceso

| Perfil | Acceso |
|---|---|
| **Público** (sin sesión) | Sólo la página de bienvenida `/`, con indicadores generales. Cualquier otra ruta redirige al login. |
| **Operador** (usuario autenticado) | Listar, ver detalle, crear y editar en todas las entidades. Panel de indicadores y API REST. |
| **Administrador** (`is_staff`) | Todo lo anterior, más **eliminar** registros (`UserPassesTestMixin`) y el admin de Django. |

Las vistas privadas usan `LoginRequiredMixin`. La API REST exige autenticación (`IsAuthenticated`).

## 6. CRUD web con vistas basadas en clases

Todas las rutas están registradas en `flota/urls.py` bajo el prefijo `/flota/`.

| Entidad | ListView | CreateView | DetailView | UpdateView | DeleteView |
|---|---|---|---|---|---|
| Vehículos | `vehiculo/listado_vehiculos/` | `vehiculo/crear_vehiculo/` | `vehiculo/<pk>/detalle_vehiculo/` | `vehiculo/<pk>/actualizar_vehiculo/` | `vehiculo/<pk>/eliminar_vehiculo/` |
| Tipos de vehículo | `tipo_vehiculo/listado_tipos_vehiculo/` | `…/crear_tipo_vehiculo/` | `…/<pk>/detalle_tipo_vehiculo/` | `…/<pk>/actualizar_tipo_vehiculo/` | `…/<pk>/eliminar_tipo_vehiculo/` |
| Conductores | `conductor/listado_conductores/` | `…/crear_conductor/` | `…/<pk>/detalle_conductor/` | `…/<pk>/actualizar_conductor/` | `…/<pk>/eliminar_conductor/` |
| Talleres | `taller/listado_talleres/` | `…/crear_taller/` | `…/<pk>/detalle_taller/` | `…/<pk>/actualizar_taller/` | `…/<pk>/eliminar_taller/` |
| Tipos de mantención | `tipo_mantencion/listado_tipos_mantencion/` | `…/crear_tipo_mantencion/` | `…/<pk>/detalle_tipo_mantencion/` | `…/<pk>/actualizar_tipo_mantencion/` | `…/<pk>/eliminar_tipo_mantencion/` |
| Mantenciones | `mantencion/listado_mantenciones/` | `…/crear_mantencion/` | `…/<pk>/detalle_mantencion/` | `…/<pk>/actualizar_mantencion/` | `…/<pk>/eliminar_mantencion/` |
| Asignaciones | `asignacion/listado_asignaciones/` | `…/crear_asignacion/` | `…/<pk>/detalle_asignacion/` | `…/<pk>/actualizar_asignacion/` | `…/<pk>/eliminar_asignacion/` |
| Incidentes | `incidente/listado_incidentes/` | `…/crear_incidente/` | `…/<pk>/detalle_incidente/` | `…/<pk>/actualizar_incidente/` | `…/<pk>/eliminar_incidente/` |
| Historial (auditoría) | `historial/listado_historial/` | — * | `historial/<pk>/detalle_historial/` | — * | — * |

Otras rutas: `/` (bienvenida pública), `/login/`, `/logout/`, `/flota/panel/` (indicadores), `/flota/api/` (API REST) y `/admin/`.

**Características del CRUD:**

- **ListView** con tabla DataTables (búsqueda, orden y paginación). Vehículos y Mantenciones tienen además filtros combinados que se procesan en el servidor (`get_queryset`): texto, estado, tipo, vehículo, taller y rango de fechas.
- **DetailView** con la información relacionada: el detalle de un vehículo muestra sus mantenciones, asignaciones, incidentes, gasto total e historial de estados.
- **CreateView / UpdateView** con mensajes de éxito (`SuccessMessageMixin`) y errores de validación junto a cada campo.
- **DeleteView** con página de **confirmación previa**. Si el registro tiene datos asociados, muestra un aviso en lugar de un error.

### \* Justificación técnica de las vistas omitidas

**`HistorialEstado` sólo tiene `ListView` y `DetailView`.** Es una entidad de **auditoría**: el sistema crea sus registros automáticamente cada vez que cambia el estado de un vehículo. Si se pudieran crear, editar o eliminar a mano, el historial dejaría de ser confiable y se perdería su propósito ("cambios de estado que deberán quedar registrados para efectos de auditoría y seguimiento"). Por la misma razón:

- su ViewSet en la API es `ReadOnlyModelViewSet`;
- el admin de Django no permite agregarlos ni modificarlos.

Por un motivo similar, el campo `Vehiculo.estado` no aparece en el formulario de vehículos: se deriva de los eventos (ver sección 3).

## 7. Formularios (`flota/forms.py`)

Todos los formularios están en `forms.py`. Ninguno se define en `views.py`.

- Usan `ModelForm` con `fields` explícitos (nunca `__all__`).
- Personalizan los controles con **widgets**: `TextInput`, `NumberInput`, `EmailInput`, `DateInput` (`type=date`), `Select`, `Textarea` y `CheckboxInput`.
- Usan atributos HTML como `class` (`form-control`, `form-select`, `form-check-input`), `placeholder`, `rows`, `min`, `step`, `maxlength`, `autofocus` y `type`.
- Personalizan los `Select`: texto *"-- Selecciona una opción --"* y querysets filtrados (sólo registros habilitados).
- Limpian datos en `clean_<campo>` (RUT normalizado, patente en mayúsculas) y validan que el kilometraje no disminuya.
- Separan responsabilidades: las reglas de negocio están en `models.py`, la presentación en `forms.py` y el flujo en `views.py`.
- Incluyen formularios de búsqueda (`FiltroVehiculoForm`, `FiltroMantencionForm`) para los listados.

## 8. API REST (acumulativa)

Router DRF en `/flota/api/` (requiere iniciar sesión):

| Endpoint | ViewSet |
|---|---|
| `/flota/api/vehiculos/` | `VehiculoViewSet` |
| `/flota/api/tipos_vehiculo/` | `TipoVehiculoViewSet` |
| `/flota/api/conductores/` | `ConductorViewSet` |
| `/flota/api/talleres/` | `TallerViewSet` |
| `/flota/api/tipos_mantencion/` | `TipoMantencionViewSet` |
| `/flota/api/mantenciones/` | `MantencionViewSet` |
| `/flota/api/asignaciones/` | `AsignacionViewSet` |
| `/flota/api/incidentes/` | `IncidenteViewSet` |
| `/flota/api/historial/` | `HistorialEstadoViewSet` (sólo lectura) |

Los serializers de operaciones ejecutan las mismas reglas de negocio (`Model.clean()`) y registran al usuario en la auditoría.

## 9. Panel de indicadores (`/flota/panel/`)

- Vehículos por estado y porcentaje de utilización de la flota.
- Mantenciones y costo de los últimos 30 días; gasto del año.
- Vehículos con mayor gasto en mantención y talleres más utilizados.
- Licencias de conducir y revisiones técnicas por vencer (próximos 30 días).
- Incidentes abiertos, actividad reciente y usuarios más activos.

## 10. Evidencias

Las evidencias de funcionamiento están en [`evidencias.pdf`](evidencias.pdf), junto a este README.
