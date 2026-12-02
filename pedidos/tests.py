"""Pruebas de las funcionalidades críticas (lámina 7 de la presentación).

Se controla la hora parchando `pedidos.services.ahora`, así las pruebas
no dependen de la hora real en que se ejecutan.
Ejecutar con:  python manage.py test pedidos
"""
from datetime import date, datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from . import services
from .models import Historial, Menu, MenuProducto, Pedido, Producto

TZ = ZoneInfo('America/Santiago')
DIA = date(2026, 12, 1)


def a_las(hora, minuto):
    return patch('pedidos.services.ahora',
                 return_value=datetime(DIA.year, DIA.month, DIA.day, hora, minuto, tzinfo=TZ))


class BaseQuickLunch(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.trabajador = User.objects.create_user('trabajador', password='ClaveSegura123')
        cls.otro = User.objects.create_user('otro', password='ClaveSegura123')
        cls.producto = Producto.objects.create(nombre='Pastel de choclo', precio=4800)
        menu = Menu.objects.create(fecha=DIA, publicado=True)
        MenuProducto.objects.create(menu=menu, producto=cls.producto)


class CreacionPedidoTests(BaseQuickLunch):
    def test_acepta_pedido_valido_y_rechaza_duplicado(self):
        with a_las(9, 0):
            pedido = services.crear_pedido(self.trabajador, self.producto.id)
            self.assertEqual(pedido.estado, 'activo')
            self.assertEqual(pedido.detalles.get().producto, self.producto)

            with self.assertRaises(services.ReglaNegocioError):
                services.crear_pedido(self.trabajador, self.producto.id)

        self.assertEqual(Pedido.objects.filter(trabajador=self.trabajador).count(), 1)


class HorarioPedidoTests(BaseQuickLunch):
    def test_permite_crear_a_las_1059(self):
        with a_las(10, 59):
            pedido = services.crear_pedido(self.trabajador, self.producto.id)
        self.assertEqual(pedido.estado, 'activo')

    def test_rechaza_crear_a_las_1100(self):
        with a_las(11, 0):
            with self.assertRaises(services.ReglaNegocioError):
                services.crear_pedido(self.trabajador, self.producto.id)
        self.assertFalse(Pedido.objects.exists())


class CancelacionPedidoTests(BaseQuickLunch):
    def test_permite_cancelar_a_las_1029_y_conserva_historial(self):
        with a_las(9, 0):
            pedido = services.crear_pedido(self.trabajador, self.producto.id)
        with a_las(10, 29):
            services.cancelar_pedido(self.trabajador, pedido.id)

        pedido.refresh_from_db()
        self.assertEqual(pedido.estado, 'cancelado')  # sigue existiendo
        acciones = list(Historial.objects.filter(pedido=pedido)
                        .order_by('fecha_hora', 'id').values_list('accion', flat=True))
        self.assertEqual(acciones, ['creado', 'cancelado'])

    def test_rechaza_cancelar_a_las_1030(self):
        with a_las(9, 0):
            pedido = services.crear_pedido(self.trabajador, self.producto.id)
        with a_las(10, 30):
            with self.assertRaises(services.ReglaNegocioError):
                services.cancelar_pedido(self.trabajador, pedido.id)

        pedido.refresh_from_db()
        self.assertEqual(pedido.estado, 'activo')


class ControlAccesoTests(BaseQuickLunch):
    """Extra (riesgo de la lámina 6): un trabajador no puede cancelar pedidos ajenos."""

    def test_no_cancela_pedido_ajeno(self):
        with a_las(9, 0):
            pedido = services.crear_pedido(self.trabajador, self.producto.id)
            self.client.force_login(self.otro)
            self.client.post(reverse('cancelar_pedido', args=[pedido.id]))

        pedido.refresh_from_db()
        self.assertEqual(pedido.estado, 'activo')

    def test_menu_requiere_login(self):
        respuesta = self.client.get(reverse('index'))
        self.assertRedirects(respuesta, f"{reverse('login')}?next=/", fetch_redirect_response=False)
