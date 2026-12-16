"""Registro de eventos de sesión (inicio, cierre e intentos fallidos).

Los eventos se escriben en la consola del servidor (logger ``flota.seguridad``)
y se muestran al usuario mediante el framework de mensajes de Django.
"""
import logging

from django.contrib import messages
from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver

logger = logging.getLogger('flota.seguridad')


def _ip(request):
    return request.META.get('REMOTE_ADDR', '-') if request else '-'


@receiver(user_logged_in)
def al_iniciar_sesion(sender, request, user, **kwargs):
    grupos = ', '.join(user.groups.values_list('name', flat=True)) or 'sin grupo'
    logger.info('LOGIN OK usuario=%s grupos=[%s] ip=%s', user.username, grupos, _ip(request))
    messages.success(request, f'Bienvenido(a), {user.get_username()}. Sesión iniciada correctamente.',
                     fail_silently=True)


@receiver(user_logged_out)
def al_cerrar_sesion(sender, request, user, **kwargs):
    nombre = user.username if user else 'anónimo'
    logger.info('LOGOUT usuario=%s ip=%s', nombre, _ip(request))
    messages.info(request, 'Sesión cerrada correctamente.', fail_silently=True)


@receiver(user_login_failed)
def al_fallar_inicio(sender, credentials, request=None, **kwargs):
    logger.warning('LOGIN FALLIDO usuario=%s ip=%s', credentials.get('username', '?'), _ip(request))
