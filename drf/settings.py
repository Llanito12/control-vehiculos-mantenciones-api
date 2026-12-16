"""
Configuración del proyecto Control de Vehículos y Mantenciones.

Los datos sensibles (SECRET_KEY, credenciales de base de datos) se leen desde
el archivo .env mediante python-decouple. El archivo .env NO se sube a GitHub
(está en .gitignore); en el repositorio sólo existe .env.example como plantilla.
"""

from pathlib import Path

from decouple import Csv, config

BASE_DIR = Path(__file__).resolve().parent.parent

# Sin valor por defecto: si falta en el .env, Django no arranca (evita usar una clave insegura)
SECRET_KEY = config('SECRET_KEY')

DEBUG = config('DEBUG', default=False, cast=bool)

ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1', cast=Csv())


INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
    'rest_framework',
    'drf_yasg',
    'flota',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'drf.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'drf.wsgi.application'


# Base de datos (MySQL). Credenciales en .env
DATABASES = {
    'default': {
        'ENGINE': config('DB_ENGINE', default='django.db.backends.mysql'),
        'NAME': config('DB_NAME'),
        'USER': config('DB_USER', default=''),
        'PASSWORD': config('DB_PASSWORD', default=''),
        'HOST': config('DB_HOST', default='localhost'),
        'PORT': config('DB_PORT', default='3306'),
        'OPTIONS': {
            # WAMP trae MyISAM por defecto: se fuerza InnoDB (transacciones y llaves foráneas reales)
            'init_command': "SET default_storage_engine=INNODB, sql_mode='STRICT_TRANS_TABLES'",
            'charset': 'utf8mb4',
        } if 'mysql' in config('DB_ENGINE', default='django.db.backends.mysql') else {},
    }
}

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# Autenticación (django.contrib.auth)
LOGIN_URL = 'login'                  # adonde se redirige a quien no ha iniciado sesión
LOGIN_REDIRECT_URL = 'panel'         # destino después de un login exitoso
LOGOUT_REDIRECT_URL = 'bienvenida'   # destino después de cerrar sesión

# Sesiones (django.contrib.sessions): se guardan en la tabla django_session
SESSION_ENGINE = 'django.contrib.sessions.backends.db'
SESSION_COOKIE_AGE = config('SESSION_COOKIE_AGE', default=3600, cast=int)  # segundos de inactividad
SESSION_SAVE_EVERY_REQUEST = True       # cada petición renueva el plazo (expira por inactividad)
SESSION_EXPIRE_AT_BROWSER_CLOSE = True  # la sesión termina al cerrar el navegador
SESSION_COOKIE_HTTPONLY = True          # JavaScript no puede leer la cookie de sesión
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SAMESITE = 'Lax'

# Seguridad básica
X_FRAME_OPTIONS = 'DENY'
SECURE_CONTENT_TYPE_NOSNIFF = True
if not DEBUG:
    # En producción (HTTPS) las cookies sólo viajan cifradas
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True


# Internacionalización
LANGUAGE_CODE = 'es-cl'
TIME_ZONE = 'America/Santiago'
USE_I18N = True
USE_TZ = True


# Archivos estáticos
STATIC_URL = 'static/'
STATICFILES_DIRS = [
    BASE_DIR / 'static',
]


# Django REST Framework: la API exige usuario autenticado Y el permiso de modelo
# correspondiente (view/add/change/delete), igual que el CRUD web.
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework.authentication.BasicAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
        'flota.permisos.PermisosModeloDjango',
    ],
    'DATETIME_FORMAT': '%d-%m-%Y %H:%M:%S',
    'DATE_FORMAT': '%d-%m-%Y',
    'DATE_INPUT_FORMATS': ['%d-%m-%Y', 'iso-8601'],
}


# Documentación OpenAPI con drf-yasg (Swagger UI en /swagger/ y ReDoc en /redoc/)
SWAGGER_SETTINGS = {
    'USE_SESSION_AUTH': True,          # botón "Django Login" usando la sesión de Django
    'LOGIN_URL': '/login/',
    'LOGOUT_URL': '/logout/',
    'SECURITY_DEFINITIONS': {
        'Basic': {'type': 'basic', 'description': 'Usuario y contraseña de Django.'},
    },
    'DOC_EXPANSION': 'list',
    'DEFAULT_MODEL_RENDERING': 'example',
    'PERSIST_AUTH': False,
}

REDOC_SETTINGS = {
    'LAZY_RENDERING': False,
    'EXPAND_RESPONSES': '200,201',
}


# Registro en consola: los eventos de login/logout aparecen en la terminal del servidor
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'simple': {'format': '[{asctime}] {levelname} {name}: {message}',
                   'style': '{', 'datefmt': '%d/%b/%Y %H:%M:%S'},
    },
    'handlers': {
        'consola': {'class': 'logging.StreamHandler', 'formatter': 'simple'},
    },
    'loggers': {
        'flota.seguridad': {'handlers': ['consola'], 'level': 'INFO', 'propagate': False},
        'django.security': {'handlers': ['consola'], 'level': 'WARNING', 'propagate': False},
    },
}
