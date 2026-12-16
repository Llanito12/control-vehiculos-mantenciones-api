from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from . import models as mo

FIXTURES = ['01_tipos_vehiculo', '02_tipos_mantencion', '03_talleres',
            '04_conductores', '05_vehiculos', '06_historial_inicial']


class BaseTest(TestCase):
    fixtures = FIXTURES

    def setUp(self):
        self.admin = get_user_model().objects.create_superuser('admin', 'a@a.cl', 'clave.segura.123')
        self.client.force_login(self.admin)
        self.vehiculo = mo.Vehiculo.objects.get(patente='KXLP21')
        self.conductor = mo.Conductor.objects.first()
        self.taller = mo.Taller.objects.first()
        self.tipo_mant = mo.TipoMantencion.objects.first()


class AccesoTest(BaseTest):
    def test_bienvenida_es_publica(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse('bienvenida')).status_code, 200)

    def test_vistas_privadas_redirigen_a_login(self):
        self.client.logout()
        respuesta = self.client.get(reverse('listado_vehiculos'))
        self.assertRedirects(respuesta, reverse('login') + '?next=' + reverse('listado_vehiculos'))

    def test_operador_no_puede_eliminar(self):
        operador = get_user_model().objects.create_user('operador', password='clave.segura.123')
        self.client.force_login(operador)
        url = reverse('eliminar_tipo_vehiculo', args=[1])
        self.assertEqual(self.client.get(url).status_code, 403)


class PantallasTest(BaseTest):
    """Todas las rutas de listado, detalle, creación, edición y eliminación responden."""

    def test_todas_las_pantallas_responden(self):
        mant = mo.Mantencion.objects.create(vehiculo=self.vehiculo, taller=self.taller,
                                            tipo=self.tipo_mant, kilometraje=60000)
        asig = mo.Asignacion.objects.create(vehiculo=mo.Vehiculo.objects.get(patente='PRTS33'),
                                            conductor=self.conductor, kilometraje_inicial=12800)
        inc = mo.Incidente.objects.create(vehiculo=self.vehiculo, tipo='MULTA', descripcion='Exceso velocidad')
        objetos = {
            'tipo_vehiculo': 1, 'vehiculo': self.vehiculo.pk, 'conductor': self.conductor.pk,
            'taller': self.taller.pk, 'tipo_mantencion': self.tipo_mant.pk,
            'mantencion': mant.pk, 'asignacion': asig.pk, 'incidente': inc.pk,
        }
        plurales = {
            'tipo_vehiculo': 'tipos_vehiculo', 'vehiculo': 'vehiculos', 'conductor': 'conductores',
            'taller': 'talleres', 'tipo_mantencion': 'tipos_mantencion', 'mantencion': 'mantenciones',
            'asignacion': 'asignaciones', 'incidente': 'incidentes',
        }
        for entidad, pk in objetos.items():
            for url in [reverse(f'listado_{plurales[entidad]}'), reverse(f'crear_{entidad}'),
                        reverse(f'detalle_{entidad}', args=[pk]),
                        reverse(f'actualizar_{entidad}', args=[pk]),
                        reverse(f'eliminar_{entidad}', args=[pk])]:
                with self.subTest(url=url):
                    self.assertEqual(self.client.get(url).status_code, 200)
        for url in [reverse('panel'), reverse('listado_historial'), reverse('detalle_historial', args=[1]),
                    reverse('listado_vehiculos') + '?q=toyota&estado=EN_MANTENCION',
                    reverse('listado_mantenciones') + '?estado=PROGRAMADA&desde=2026-01-01',
                    '/flota/api/', '/flota/api/vehiculos/', '/flota/api/historial/']:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)


class CrudVehiculoTest(BaseTest):
    def test_crear_editar_eliminar(self):
        datos = {'patente': 'ab1234', 'tipo': 2, 'marca': 'Ford', 'modelo': 'Ranger', 'anio': 2021,
                 'color': 'Negro', 'kilometraje': 1000, 'habilitado': 'on'}
        respuesta = self.client.post(reverse('crear_vehiculo'), datos)
        self.assertRedirects(respuesta, reverse('listado_vehiculos'))
        v = mo.Vehiculo.objects.get(patente='AB1234')
        self.assertEqual(v.historial.count(), 1)

        datos['kilometraje'] = 2500
        datos['patente'] = 'AB1234'
        respuesta = self.client.post(reverse('actualizar_vehiculo', args=[v.pk]), datos)
        self.assertRedirects(respuesta, reverse('listado_vehiculos'))
        v.refresh_from_db()
        self.assertEqual(v.kilometraje, 2500)

        respuesta = self.client.post(reverse('eliminar_vehiculo', args=[v.pk]))
        self.assertRedirects(respuesta, reverse('listado_vehiculos'))
        self.assertFalse(mo.Vehiculo.objects.filter(pk=v.pk).exists())

    def test_patente_invalida(self):
        datos = {'patente': '123ABC', 'tipo': 2, 'marca': 'Ford', 'modelo': 'Ranger',
                 'anio': 2021, 'kilometraje': 0}
        respuesta = self.client.post(reverse('crear_vehiculo'), datos)
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn('patente', respuesta.context['form'].errors)

    def test_kilometraje_no_disminuye(self):
        datos = {'patente': 'KXLP21', 'tipo': 2, 'marca': 'Toyota', 'modelo': 'Hilux',
                 'anio': 2022, 'kilometraje': 100}
        respuesta = self.client.post(reverse('actualizar_vehiculo', args=[self.vehiculo.pk]), datos)
        self.assertIn('kilometraje', respuesta.context['form'].errors)

    def test_eliminar_protegido_muestra_aviso(self):
        mo.Mantencion.objects.create(vehiculo=self.vehiculo, taller=self.taller,
                                     tipo=self.tipo_mant, kilometraje=60000)
        respuesta = self.client.post(reverse('eliminar_vehiculo', args=[self.vehiculo.pk]))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'No es posible eliminar')
        self.assertTrue(mo.Vehiculo.objects.filter(pk=self.vehiculo.pk).exists())


class ReglasNegocioTest(BaseTest):
    def test_rut_invalido(self):
        datos = {'rut': '12345678-0', 'nombres': 'X', 'apellidos': 'Y', 'email': 'x@y.cl',
                 'telefono': '+56911111111', 'clase_licencia': 'B',
                 'vencimiento_licencia': '2030-01-01', 'fecha_ingreso': '2024-01-01'}
        respuesta = self.client.post(reverse('crear_conductor'), datos)
        self.assertIn('rut', respuesta.context['form'].errors)

    def test_flujo_de_estados_y_auditoria(self):
        # 1. Asignación -> ASIGNADO
        self.client.post(reverse('crear_asignacion'), {
            'vehiculo': self.vehiculo.pk, 'conductor': self.conductor.pk,
            'fecha_inicio': date.today().isoformat(), 'kilometraje_inicial': 58400})
        self.vehiculo.refresh_from_db()
        self.assertEqual(self.vehiculo.estado, mo.Vehiculo.ASIGNADO)

        # 2. El mismo vehículo no puede asignarse dos veces
        otro = mo.Conductor.objects.exclude(pk=self.conductor.pk).first()
        respuesta = self.client.post(reverse('crear_asignacion'), {
            'vehiculo': self.vehiculo.pk, 'conductor': otro.pk,
            'fecha_inicio': date.today().isoformat(), 'kilometraje_inicial': 58400})
        self.assertIn('vehiculo', respuesta.context['form'].errors)

        # 3. Mantención en proceso -> EN_MANTENCION
        self.client.post(reverse('crear_mantencion'), {
            'vehiculo': self.vehiculo.pk, 'taller': self.taller.pk, 'tipo': self.tipo_mant.pk,
            'estado': 'EN_PROCESO', 'fecha_ingreso': date.today().isoformat(),
            'kilometraje': 58900, 'costo': 0})
        self.vehiculo.refresh_from_db()
        self.assertEqual(self.vehiculo.estado, mo.Vehiculo.EN_MANTENCION)
        self.assertEqual(self.vehiculo.kilometraje, 58900)

        # 4. Finalizar mantención -> vuelve a ASIGNADO
        mant = mo.Mantencion.objects.get()
        respuesta = self.client.post(reverse('actualizar_mantencion', args=[mant.pk]), {
            'taller': self.taller.pk, 'tipo': self.tipo_mant.pk, 'estado': 'FINALIZADA',
            'fecha_ingreso': date.today().isoformat(), 'fecha_salida': date.today().isoformat(),
            'kilometraje': 58900, 'costo': 85000})
        self.assertRedirects(respuesta, reverse('listado_mantenciones'))
        self.vehiculo.refresh_from_db()
        self.assertEqual(self.vehiculo.estado, mo.Vehiculo.ASIGNADO)

        # 5. Incidente grave -> FUERA_SERVICIO; al resolverlo vuelve a ASIGNADO
        self.client.post(reverse('crear_incidente'), {
            'vehiculo': self.vehiculo.pk, 'tipo': 'ACCIDENTE', 'gravedad': 'GRAVE',
            'fecha': date.today().isoformat(), 'descripcion': 'Choque'})
        self.vehiculo.refresh_from_db()
        self.assertEqual(self.vehiculo.estado, mo.Vehiculo.FUERA_SERVICIO)
        inc = mo.Incidente.objects.get()
        self.client.post(reverse('actualizar_incidente', args=[inc.pk]), {
            'tipo': 'ACCIDENTE', 'gravedad': 'GRAVE', 'fecha': date.today().isoformat(),
            'descripcion': 'Choque', 'resuelto': 'on', 'fecha_resolucion': date.today().isoformat()})
        self.vehiculo.refresh_from_db()
        self.assertEqual(self.vehiculo.estado, mo.Vehiculo.ASIGNADO)

        # 6. Cerrar asignación -> DISPONIBLE
        asig = mo.Asignacion.objects.get()
        self.client.post(reverse('actualizar_asignacion', args=[asig.pk]), {
            'fecha_inicio': date.today().isoformat(), 'kilometraje_inicial': 58400,
            'fecha_fin': date.today().isoformat(), 'kilometraje_final': 59500})
        self.vehiculo.refresh_from_db()
        self.assertEqual(self.vehiculo.estado, mo.Vehiculo.DISPONIBLE)
        self.assertEqual(self.vehiculo.kilometraje, 59500)

        # Cada cambio quedó auditado con su usuario
        cambios = self.vehiculo.historial.exclude(estado_anterior='')
        self.assertEqual(cambios.count(), 6)
        self.assertTrue(all(h.usuario == self.admin for h in cambios))

    def test_licencia_vencida_no_permite_asignar(self):
        self.conductor.vencimiento_licencia = date.today() - timedelta(days=1)
        self.conductor.save()
        respuesta = self.client.post(reverse('crear_asignacion'), {
            'vehiculo': self.vehiculo.pk, 'conductor': self.conductor.pk,
            'fecha_inicio': date.today().isoformat(), 'kilometraje_inicial': 58400})
        self.assertIn('conductor', respuesta.context['form'].errors)

    def test_mantencion_fechas_incoherentes(self):
        respuesta = self.client.post(reverse('crear_mantencion'), {
            'vehiculo': self.vehiculo.pk, 'taller': self.taller.pk, 'tipo': self.tipo_mant.pk,
            'estado': 'FINALIZADA', 'fecha_ingreso': '2026-10-10', 'fecha_salida': '2026-10-01',
            'kilometraje': 58400, 'costo': 1000})
        self.assertIn('fecha_salida', respuesta.context['form'].errors)


class ApiTest(BaseTest):
    def test_api_aplica_reglas_de_negocio(self):
        respuesta = self.client.post('/flota/api/mantenciones/', {
            'vehiculo': self.vehiculo.pk, 'taller': self.taller.pk, 'tipo': self.tipo_mant.pk,
            'estado': 'EN_PROCESO', 'fecha_ingreso': date.today().isoformat(),
            'kilometraje': 60000, 'costo': 0})
        self.assertEqual(respuesta.status_code, 201, respuesta.content)
        self.vehiculo.refresh_from_db()
        self.assertEqual(self.vehiculo.estado, mo.Vehiculo.EN_MANTENCION)
        self.assertEqual(self.vehiculo.historial.first().usuario, self.admin)

        respuesta = self.client.post('/flota/api/mantenciones/', {
            'vehiculo': self.vehiculo.pk, 'taller': self.taller.pk, 'tipo': self.tipo_mant.pk,
            'estado': 'EN_PROCESO', 'fecha_ingreso': date.today().isoformat(),
            'kilometraje': 60000, 'costo': 0})
        self.assertEqual(respuesta.status_code, 400)

    def test_api_requiere_autenticacion(self):
        self.client.logout()
        self.assertEqual(self.client.get('/flota/api/vehiculos/').status_code, 403)

    def test_historial_api_solo_lectura(self):
        self.assertEqual(self.client.post('/flota/api/historial/', {}).status_code, 405)


# ---------------------------------------------------------------------------
# Evaluación 4: autenticación, sesiones, permisos, grupos y documentación
# ---------------------------------------------------------------------------

from django.contrib.auth.models import Group
from django.core.management import call_command


class GruposYPermisosTest(TestCase):
    fixtures = FIXTURES

    def setUp(self):
        call_command('crear_grupos', '--usuarios-demo', '--password', 'clave.segura.123', verbosity=0)
        Usuario = get_user_model()
        self.admin_flota = Usuario.objects.get(username='admin_flota')
        self.operador = Usuario.objects.get(username='operador')
        self.consultor = Usuario.objects.get(username='consultor')
        self.sin_grupo = Usuario.objects.create_user('sin_grupo', password='clave.segura.123')

    def test_grupos_creados_y_usuarios_asignados(self):
        self.assertEqual(set(Group.objects.values_list('name', flat=True)),
                         {'Administradores', 'Operadores', 'Consultores'})
        self.assertTrue(self.operador.groups.filter(name='Operadores').exists())
        self.assertTrue(self.admin_flota.is_staff)

    def test_permisos_por_grupo(self):
        self.assertTrue(self.admin_flota.has_perm('flota.delete_vehiculo'))
        self.assertTrue(self.operador.has_perm('flota.add_vehiculo'))
        self.assertFalse(self.operador.has_perm('flota.delete_vehiculo'))
        self.assertFalse(self.operador.has_perm('flota.add_tipovehiculo'))
        self.assertTrue(self.consultor.has_perm('flota.view_vehiculo'))
        self.assertFalse(self.consultor.has_perm('flota.change_vehiculo'))
        # El historial es de auditoría: nadie (salvo superusuario) lo modifica
        self.assertFalse(self.admin_flota.has_perm('flota.change_historialestado'))

    def test_login_y_logout(self):
        respuesta = self.client.post(reverse('login'), {'username': 'operador', 'password': 'clave.segura.123'})
        self.assertRedirects(respuesta, reverse('panel'))
        self.assertIn('_auth_user_id', self.client.session)
        respuesta = self.client.post(reverse('logout'))
        self.assertRedirects(respuesta, reverse('bienvenida'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_login_incorrecto(self):
        respuesta = self.client.post(reverse('login'), {'username': 'operador', 'password': 'mala'})
        self.assertEqual(respuesta.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_consultor_puede_ver_pero_no_crear(self):
        self.client.force_login(self.consultor)
        self.assertEqual(self.client.get(reverse('listado_vehiculos')).status_code, 200)
        self.assertEqual(self.client.get(reverse('crear_vehiculo')).status_code, 403)

    def test_operador_crea_pero_no_elimina(self):
        self.client.force_login(self.operador)
        self.assertEqual(self.client.get(reverse('crear_vehiculo')).status_code, 200)
        self.assertEqual(self.client.get(reverse('eliminar_vehiculo', args=[1])).status_code, 403)
        self.assertEqual(self.client.get(reverse('crear_tipo_vehiculo')).status_code, 403)

    def test_administrador_puede_eliminar(self):
        self.client.force_login(self.admin_flota)
        self.assertEqual(self.client.get(reverse('eliminar_tipo_vehiculo', args=[1])).status_code, 200)

    def test_usuario_sin_grupo_no_ve_listados(self):
        self.client.force_login(self.sin_grupo)
        self.assertEqual(self.client.get(reverse('listado_vehiculos')).status_code, 403)

    def test_api_respeta_permisos(self):
        self.client.force_login(self.consultor)
        self.assertEqual(self.client.get('/flota/api/vehiculos/').status_code, 200)
        self.assertEqual(self.client.post('/flota/api/tipos_vehiculo/', {'nombre': 'Bus'}).status_code, 403)
        self.client.force_login(self.sin_grupo)
        self.assertEqual(self.client.get('/flota/api/vehiculos/').status_code, 403)

    def test_mi_sesion(self):
        self.client.force_login(self.operador)
        respuesta = self.client.get(reverse('mi_sesion'))
        self.assertContains(respuesta, 'Operadores')
        self.assertContains(respuesta, 'flota.add_vehiculo')


class DocumentacionApiTest(TestCase):
    def test_swagger_redoc_y_esquema(self):
        self.assertEqual(self.client.get(reverse('schema-swagger-ui')).status_code, 200)
        self.assertEqual(self.client.get(reverse('schema-redoc')).status_code, 200)
        respuesta = self.client.get('/swagger.json')
        self.assertEqual(respuesta.status_code, 200)
        esquema = respuesta.json()
        self.assertIn('/flota/api/vehiculos/', esquema['paths'])
        self.assertIn('/flota/api/vehiculos/{id}/historial/', esquema['paths'])
