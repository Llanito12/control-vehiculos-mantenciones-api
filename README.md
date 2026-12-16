# FlotaControl · Control de Vehículos y Mantenciones

**Proyecto 11 · Programación Backend · INACAP 2026 · Evaluación N° 4 (Seguridad, autenticación, permisos y documentación de APIs)**

Sistema web en Django para que una empresa con flota centralice la gestión de vehículos, conductores, talleres, mantenciones e incidentes. Guarda un historial consistente y auditable de cada cambio de estado de los vehículos.

El proyecto es acumulativo e incluye:

- **Evaluaciones anteriores:** modelo de datos, migraciones, API REST (serializers, ViewSets y Router), configuración por variables de entorno (`.env`) y scripts SQL.
- **Evaluación 3:** CRUD web completo con vistas basadas en clases (`ListView`, `DetailView`, `CreateView`, `UpdateView`, `DeleteView`), formularios `ModelForm` con widgets en `forms.py` y navegación entre pantallas.
- **Esta evaluación (N° 4):** login/logout con las vistas nativas de Django, control de sesiones, `LoginRequiredMixin` + `PermissionRequiredMixin` en todas las vistas, permisos CRUD por **grupos** (Administradores, Operadores, Consultores), API REST protegida con los mismos permisos, configuración segura con `.env` y documentación OpenAPI con **drf-yasg** (Swagger y ReDoc).

---

## 1. Tecnologías

| Componente | Versión |
|---|---|
| Python | 3.13+ |
| Django | 6.1 |
| Django REST Framework | 3.18 |
| drf-yasg (Swagger / ReDoc, OpenAPI 2.0) | 1.21 |
| MySQL / MariaDB (WAMP) | 8.x / 11.x |
| mysqlclient · python-decouple | 2.3 · 3.8 |
| Bootstrap (Bootswatch Superhero) · DataTables · jQuery | 5.3 · 2.x · 4.0 |

## 2. Estructura del proyecto

```
llanosproyecto/
├── drf/                    # Motor Django: settings.py (lee .env) y urls.py (incluye Swagger/ReDoc)
├── flota/                  # Aplicación
│   ├── management/commands/crear_grupos.py  # Crea grupos, permisos y usuarios de prueba
│   ├── permisos.py         # Permisos de la API (DjangoModelPermissions + lectura)
│   ├── signals.py          # Registro de login / logout / intentos fallidos
│   ├── models.py           # Modelo de datos y reglas de negocio
│   ├── validadores.py      # Validación de RUT, patente, teléfono y año
│   ├── forms.py            # TODOS los formularios (ModelForm + widgets)
│   ├── views.py            # Vistas CBV del CRUD web (LoginRequired + PermissionRequired) + panel + mi sesión
│   ├── serializer.py       # Serializers de la API REST
│   ├── view_sets.py        # ViewSets de la API REST documentados con drf-yasg
│   ├── urls.py             # Rutas del CRUD web y Router de la API
│   ├── admin.py            # Registro en el administrador de Django
│   ├── tests.py            # Pruebas automatizadas
│   ├── fixtures/           # Datos iniciales (JSON)
│   └── templates/          # base.html, bienvenida.html, 403.html, 404.html, login y plantillas por entidad
├── static/                 # Bootstrap, DataTables, jQuery
├── sql/
│   ├── 01_crear_base_datos.sql
│   ├── 02_crear_usuario.sql
│   └── 03_consultar_grupos_permisos.sql
├── .env.example            # Plantilla de variables de entorno (el .env real NO se sube)
├── .gitignore              # Excluye .env, venv, cachés y bases locales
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
   - `sql/03_consultar_grupos_permisos.sql` (opcional, **después** del paso 4): consultas para verificar grupos, permisos, usuarios y sesiones.
3. **Variables de entorno.** Copiar `.env.example` como `.env` y completar los valores (la contraseña de la BD debe coincidir con la del script SQL):
   ```
   copy .env.example .env
   ```
   Generar una `SECRET_KEY` propia y pegarla en el `.env`:
   ```
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```
   | Variable | Uso |
   |---|---|
   | `SECRET_KEY` | Clave criptográfica de Django (firma sesiones y tokens CSRF). Obligatoria, sin valor por defecto. |
   | `DEBUG`, `ALLOWED_HOSTS` | Modo desarrollo y hosts permitidos. |
   | `DB_ENGINE`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | Conexión a MySQL. |
   | `SESSION_COOKIE_AGE` | Segundos de inactividad antes de que expire la sesión. |
   | `USUARIOS_DEMO_PASSWORD` | Contraseña de los usuarios de prueba que crea `crear_grupos`. |
   > `settings.py` fuerza el motor **InnoDB** en la conexión: WAMP trae MyISAM por defecto, que no admite llaves foráneas reales y provoca el error *"Specified key was too long"* al migrar.

4. **Migraciones y datos iniciales**
   ```
   python manage.py migrate
   python manage.py loaddata 01_tipos_vehiculo 02_tipos_mantencion 03_talleres 04_conductores 05_vehiculos 06_historial_inicial
   python manage.py crear_grupos --usuarios-demo
   python manage.py createsuperuser
   ```
   `crear_grupos` crea los grupos **Administradores**, **Operadores** y **Consultores**, les asigna sus permisos y, con `--usuarios-demo`, crea los usuarios `admin_flota`, `operador` y `consultor` (contraseña = `USUARIOS_DEMO_PASSWORD` del `.env`).
5. **Levantar el servidor**
   ```
   python manage.py runserver
   ```
   Abrir http://127.0.0.1:8000/ · Swagger: http://127.0.0.1:8000/swagger/ · ReDoc: http://127.0.0.1:8000/redoc/

6. **Pruebas automatizadas** (opcional, 26 pruebas)
   ```
   python manage.py test flota
   ```

## 5. Autenticación, sesiones, permisos y grupos

### 5.1 Autenticación (login / logout)

- Se usan las vistas nativas `django.contrib.auth.views.LoginView` (`/login/`) y `LogoutView` (`/logout/`).
- El logout se hace por **POST** con token CSRF (botón "Cerrar sesión"), como exige Django 5+.
- Redirecciones en `settings.py`: `LOGIN_URL = 'login'`, `LOGIN_REDIRECT_URL = 'panel'`, `LOGOUT_REDIRECT_URL = 'bienvenida'`. Si un usuario sin sesión entra a una ruta privada, se redirige a `/login/?next=<ruta>` y, tras ingresar, vuelve a esa ruta.
- `flota/signals.py` escucha `user_logged_in`, `user_logged_out` y `user_login_failed`: muestra un mensaje al usuario y deja el registro en la **terminal del servidor** (`LOGIN OK usuario=operador grupos=[Operadores] ...`, `LOGOUT ...`, `LOGIN FALLIDO ...`).

### 5.2 Sesiones

| Configuración | Valor | Efecto |
|---|---|---|
| `SESSION_ENGINE` | `backends.db` | Las sesiones se guardan en la tabla `django_session`. |
| `SESSION_COOKIE_AGE` | 3600 (desde `.env`) | La sesión expira tras 1 hora de inactividad. |
| `SESSION_SAVE_EVERY_REQUEST` | `True` | Cada petición renueva el plazo. |
| `SESSION_EXPIRE_AT_BROWSER_CLOSE` | `True` | La sesión termina al cerrar el navegador. |
| `SESSION_COOKIE_HTTPONLY` | `True` | JavaScript no puede leer la cookie `sessionid`. |
| `SESSION_COOKIE_SECURE` / `CSRF_COOKIE_SECURE` | `True` si `DEBUG=False` | Las cookies sólo viajan por HTTPS en producción. |

La pantalla **Mi sesión** (`/flota/mi_sesion/`, clic en el nombre de usuario) muestra el usuario, sus grupos, el último ingreso, la expiración de la sesión y la lista de **permisos efectivos**.

### 5.3 Permisos en las vistas web (`LoginRequiredMixin` + `PermissionRequiredMixin`)

Django crea cuatro permisos por modelo: `view_`, `add_`, `change_` y `delete_<modelo>`. En `flota/views.py` el mixin `PermisoModeloMixin` (hereda de `PermissionRequiredMixin`) calcula el permiso según la acción de la vista:

| Vista | Mixins | Permiso exigido (ej. vehículos) |
|---|---|---|
| `ListView`, `DetailView` | `VerMixin` = `LoginRequiredMixin` + `PermisoModeloMixin` | `flota.view_vehiculo` |
| `CreateView` | `CrearMixin` | `flota.add_vehiculo` |
| `UpdateView` | `EditarMixin` | `flota.change_vehiculo` |
| `DeleteView` | `EliminarMixin` | `flota.delete_vehiculo` |
| Panel, Mi sesión | `LoginRequiredMixin` | sólo sesión iniciada |

- Sin sesión → redirección a `/login/` (302).
- Con sesión pero sin permiso → **403** con la plantilla `403.html` ("Acceso denegado").
- Además, en las plantillas los botones *Agregar*, *Editar* y *Eliminar* sólo aparecen si el usuario tiene el permiso (`{% if perms.flota.add_vehiculo %}`). Ocultar el botón es comodidad; la **restricción real** la hace la vista.

### 5.4 Grupos y perfiles

Los grupos se crean con `python manage.py crear_grupos` (`flota/management/commands/crear_grupos.py`) y se pueden administrar en `/admin/` (Autenticación y autorización → Grupos / Usuarios).

| Permiso | Administradores | Operadores | Consultores |
|---|---|---|---|
| Vehículos, conductores, talleres, asignaciones, mantenciones, incidentes | ver · crear · editar · **eliminar** | ver · crear · editar | ver |
| Tipos de vehículo y tipos de mantención (catálogos) | ver · crear · editar · eliminar | ver | ver |
| Historial de estados (auditoría) | ver | ver | ver |
| Usuarios y grupos en `/admin/` | ver · crear · editar usuarios; ver · editar grupos | — | — |

| Usuario de prueba | Grupo | `is_staff` |
|---|---|---|
| `admin_flota` | Administradores | Sí (entra a `/admin/`) |
| `operador` | Operadores | No |
| `consultor` | Consultores | No |

Nadie (salvo el superusuario) puede crear, editar ni eliminar el historial: es auditoría generada por el sistema. Un usuario **sin grupo** puede iniciar sesión pero recibe 403 en todos los listados.

### 5.5 Seguridad de la configuración

- `SECRET_KEY`, credenciales de la base de datos y la contraseña de los usuarios de prueba se leen del `.env` con **python-decouple** (`config(...)`). `SECRET_KEY` no tiene valor por defecto: si falta, el proyecto no arranca.
- El `.env` real está en `.gitignore` y **no se sube** a GitHub; el repositorio sólo trae `.env.example` con valores de ejemplo.
- Los scripts SQL no contienen la contraseña real (usan un marcador que se reemplaza localmente).
- Las contraseñas de usuarios se guardan con hash (PBKDF2) y se validan con `AUTH_PASSWORD_VALIDATORS`.
- Protección CSRF en todos los formularios, `X_FRAME_OPTIONS = 'DENY'` y cookies `HttpOnly`.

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

Otras rutas: `/` (bienvenida pública), `/login/`, `/logout/`, `/flota/panel/` (indicadores), `/flota/mi_sesion/`, `/flota/api/` (API REST), `/swagger/`, `/redoc/`, `/swagger.json` y `/admin/`.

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

Router DRF en `/flota/api/`. Requiere iniciar sesión **y** el permiso del modelo (`flota/permisos.py`, clase `PermisosModeloDjango`):

| Método HTTP | Permiso exigido |
|---|---|
| GET / HEAD | `flota.view_<modelo>` |
| POST | `flota.add_<modelo>` |
| PUT / PATCH | `flota.change_<modelo>` |
| DELETE | `flota.delete_<modelo>` |

Así la API aplica exactamente los mismos permisos de grupo que el CRUD web (por ejemplo, un *Consultor* recibe 403 al hacer POST).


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
| `/flota/api/vehiculos/{id}/historial/` | Acción extra `historial` de `VehiculoViewSet` |
| `/flota/api/historial/` | `HistorialEstadoViewSet` (sólo lectura) |

Filtros por parámetros de consulta: `/flota/api/vehiculos/?estado=DISPONIBLE&patente=KX&tipo=1` y `/flota/api/mantenciones/?estado=EN_PROCESO&vehiculo=1&taller=2`.

Los serializers de operaciones ejecutan las mismas reglas de negocio (`Model.clean()`) y registran al usuario en la auditoría.

## 9. Documentación OpenAPI (drf-yasg)

| Ruta | Contenido |
|---|---|
| `/swagger/` | **Swagger UI**: lista todos los endpoints, sus parámetros, cuerpos de petición y respuestas; permite probarlos con *Try it out*. |
| `/redoc/` | **ReDoc**: la misma especificación en formato de documento de lectura. |
| `/swagger.json` · `/swagger.yaml` | Especificación OpenAPI 2.0 descargable. |

- Configuración en `drf/urls.py` (`get_schema_view` con título, versión, descripción, contacto y licencia) y en `settings.py` (`SWAGGER_SETTINGS`, `REDOC_SETTINGS`).
- Cada operación (`list`, `retrieve`, `create`, `update`, `partial_update`, `destroy`) tiene resumen, descripción con el permiso exigido y respuestas documentadas (200/201, 204, 400, 401, 403, 404) mediante `swagger_auto_schema` (decorador `documentar` en `flota/view_sets.py`).
- Se documentan los parámetros de consulta (filtros) y los campos calculados (`help_text` en los serializers).
- La documentación es pública, pero los endpoints siguen protegidos: para usar *Try it out* hay que iniciar sesión (botón **Django Login**) o usar **Authorize** con autenticación Basic. Con el usuario `consultor`, un POST devuelve **403**, lo que permite evidenciar la restricción por permisos desde Swagger.

## 10. Panel de indicadores (`/flota/panel/`)

- Vehículos por estado y porcentaje de utilización de la flota.
- Mantenciones y costo de los últimos 30 días; gasto del año.
- Vehículos con mayor gasto en mantención y talleres más utilizados.
- Licencias de conducir y revisiones técnicas por vencer (próximos 30 días).
- Incidentes abiertos, actividad reciente y usuarios más activos.

## 11. Evidencias

Las evidencias de funcionamiento están en [`evidencias.pdf`](evidencias.pdf), junto a este README. Cada captura muestra la URL, la página completa y la terminal del servidor con las peticiones HTTP y sus códigos de respuesta:

| # | Evidencia | Cómo obtenerla |
|---|---|---|
| 1 | Inicio de sesión | `/login/` con `operador` → redirige a `/flota/panel/`; terminal: `LOGIN OK usuario=operador` y `POST /login/ 302`. |
| 2 | Cierre de sesión | Botón *Cerrar sesión* → `/`; terminal: `LOGOUT` y `POST /logout/ 302`. |
| 3 | Protección sin sesión | Abrir `/flota/vehiculo/listado_vehiculos/` sin sesión → `302` a `/login/?next=...`. |
| 4 | Acceso autorizado | `operador` en `/flota/vehiculo/crear_vehiculo/` → `200`. |
| 5 | Acceso denegado por permisos | `consultor` en `/flota/vehiculo/crear_vehiculo/` u `operador` en `.../eliminar_vehiculo/` → página 403 y `GET ... 403` en la terminal. |
| 6 | API con permisos | `consultor`: GET `/flota/api/vehiculos/` → 200; POST desde Swagger → 403. |
| 7 | Administración de grupos | `/admin/auth/group/` con los 3 grupos y el detalle de permisos de uno. |
| 8 | Administración de usuarios/permisos | `/admin/auth/user/<id>/change/` mostrando grupo y permisos; `/flota/mi_sesion/`. |
| 9 | Swagger operativo | `/swagger/` con endpoints, parámetros y respuestas. |
| 10 | ReDoc operativo | `/redoc/`. |
| 11 | Variables de entorno | `.env.example`, `.gitignore` y `settings.py` (sin secretos en el código). |

