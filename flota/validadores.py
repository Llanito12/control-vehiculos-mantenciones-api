import re
from datetime import date

from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator


def normalizar_rut(rut):
    """Deja el RUT en formato 12345678-9 (sin puntos, DV en mayúscula)."""
    if not rut:
        return rut
    rut = rut.replace('.', '').replace(' ', '').upper()
    if '-' not in rut and len(rut) > 1:
        rut = f'{rut[:-1]}-{rut[-1]}'
    return rut


def calcular_dv(cuerpo):
    suma, multiplo = 0, 2
    for digito in reversed(cuerpo):
        suma += int(digito) * multiplo
        multiplo = 2 if multiplo == 7 else multiplo + 1
    resto = 11 - (suma % 11)
    if resto == 11:
        return '0'
    if resto == 10:
        return 'K'
    return str(resto)


def validar_rut(valor):
    """Valida formato y dígito verificador de un RUT chileno."""
    rut = normalizar_rut(valor)
    if not re.match(r'^\d{7,8}-[\dK]$', rut or ''):
        raise ValidationError('Formato de RUT inválido. Use 12345678-9.')
    cuerpo, dv = rut.split('-')
    if calcular_dv(cuerpo) != dv:
        raise ValidationError('El dígito verificador del RUT no es válido.')


validar_patente = RegexValidator(
    regex=r'^([A-Z]{2}\d{4}|[A-Z]{4}\d{2})$',
    message='Patente inválida. Formatos aceptados: AB1234 o ABCD12 (sin guiones).'
)

validar_telefono = RegexValidator(
    regex=r'^\+?\d{8,12}$',
    message='Teléfono inválido. Use sólo números, por ejemplo +56912345678.'
)


def validar_anio(valor):
    if valor > date.today().year + 1:
        raise ValidationError('El año no puede ser mayor a %(max)s.', params={'max': date.today().year + 1})
