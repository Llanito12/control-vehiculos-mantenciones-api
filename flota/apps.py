from django.apps import AppConfig


class FlotaConfig(AppConfig):
    name = 'flota'
    verbose_name = 'Control de flota'

    def ready(self):
        from . import signals  # noqa: F401  (registra los receptores de login/logout)
