"""Pruebas de reglas, permisos y rollback usando las migraciones de MariaDB."""

from datetime import date, datetime
from io import StringIO
from unittest.mock import DEFAULT, patch
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from . import services
from .forms import ProductoForm
from .management.commands.menu_demo import PRODUCTOS
from .models import (
    DetallePedido, Historial, Menu, MenuProducto, Pedido, Producto,
)

TZ = ZoneInfo('America/Santiago')
DIA = date(2026, 12, 1)


def a_las(hora: int, minuto: int, segundo: int = 0):
    """Simula la hora de negocio sin cambiar las marcas de Django."""
    return patch('pedidos.services.ahora',
                 return_value=datetime(
                     DIA.year, DIA.month, DIA.day, hora, minuto, segundo,
                     tzinfo=TZ,
                 ))


class BaseQuickLunch(TestCase):
    """Datos ficticios compartidos; Django aísla los cambios de cada prueba."""

    @classmethod
    def setUpTestData(cls) -> None:
        """Crea dos trabajadores y un menú publicado para la fecha simulada."""
        modelo_usuario = get_user_model()
        cls.trabajador = modelo_usuario.objects.create_user(
            'trabajador', password='ClaveSegura123',
        )
        cls.otro = modelo_usuario.objects.create_user(
            'otro', password='ClaveSegura123',
        )
        cls.producto = Producto.objects.create(
            nombre='Pastel de choclo', precio=4800,
        )
        menu = Menu.objects.create(fecha=DIA, publicado=True)
        MenuProducto.objects.create(menu=menu, producto=cls.producto)


class CreacionPedidoTests(BaseQuickLunch):
    """Comprueba la selección, los duplicados y la auditoría de creación."""

    def test_acepta_pedido_valido_y_rechaza_duplicado(self) -> None:
        """Acepta el primer pedido y rechaza el segundo para la misma fecha."""
        with a_las(9, 0):
            pedido = services.crear_pedido(self.trabajador, self.producto.id)
            self.assertEqual(pedido.estado, 'activo')
            self.assertEqual(pedido.detalles.get().producto, self.producto)

            with self.assertRaises(services.ReglaNegocioError):
                services.crear_pedido(self.trabajador, self.producto.id)

        self.assertEqual(
            Pedido.objects.filter(trabajador=self.trabajador).count(), 1,
        )


class HorarioPedidoTests(BaseQuickLunch):
    """Comprueba el segundo anterior y el instante exacto del cierre."""

    def test_permite_crear_a_las_1059(self) -> None:
        """Acepta la creaci?n a las 10:59:59."""
        with a_las(10, 59, 59):
            pedido = services.crear_pedido(self.trabajador, self.producto.id)
        self.assertEqual(pedido.estado, 'activo')

    def test_rechaza_crear_a_las_1100(self) -> None:
        """Rechaza la creaci?n exactamente a las 11:00:00."""
        with a_las(11, 0):
            with self.assertRaises(services.ReglaNegocioError):
                services.crear_pedido(self.trabajador, self.producto.id)
        self.assertFalse(Pedido.objects.exists())


class CancelacionPedidoTests(BaseQuickLunch):
    """Comprueba el horario y la conservación de pedidos y auditoría."""

    def test_permite_cancelar_a_las_1029_y_conserva_historial(self) -> None:
        """Cancela a las 10:29:59 y conserva las dos acciones."""
        with a_las(9, 0):
            pedido = services.crear_pedido(self.trabajador, self.producto.id)
        with a_las(10, 29, 59):
            services.cancelar_pedido(self.trabajador, pedido.id)

        pedido.refresh_from_db()
        self.assertEqual(pedido.estado, 'cancelado')  # sigue existiendo
        acciones = list(
            Historial.objects.filter(pedido=pedido)
            .order_by('fecha_hora', 'id').values_list('accion', flat=True)
        )
        self.assertEqual(acciones, ['creado', 'cancelado'])

    def test_rechaza_cancelar_a_las_1030(self) -> None:
        """Rechaza la cancelaci?n exactamente a las 10:30:00."""
        with a_las(9, 0):
            pedido = services.crear_pedido(self.trabajador, self.producto.id)
        with a_las(10, 30):
            with self.assertRaises(services.ReglaNegocioError):
                services.cancelar_pedido(self.trabajador, pedido.id)

        pedido.refresh_from_db()
        self.assertEqual(pedido.estado, 'activo')


class ControlAccesoTests(BaseQuickLunch):
    """Impide consultar el menú sin sesión y cancelar pedidos ajenos."""

    def test_no_cancela_pedido_ajeno(self) -> None:
        """Impide cancelar una solicitud de otro trabajador desde la vista."""
        with a_las(9, 0):
            pedido = services.crear_pedido(self.trabajador, self.producto.id)
            self.client.force_login(self.otro)
            self.client.post(reverse('cancelar_pedido', args=[pedido.id]))

        pedido.refresh_from_db()
        self.assertEqual(pedido.estado, 'activo')

    def test_menu_requiere_login(self) -> None:
        """Redirige al inicio de sesi?n si no existe autenticaci?n."""
        respuesta = self.client.get(reverse('index'))
        self.assertRedirects(
            respuesta, f"{reverse('login')}?next=/",
            fetch_redirect_response=False,
        )


class IntegridadPedidoTests(BaseQuickLunch):
    """Valida productos y la indivisibilidad del pedido y su historial."""

    def test_rechaza_producto_inactivo(self) -> None:
        """Rechaza productos deshabilitados aunque pertenezcan al men?."""
        self.producto.activo = False
        self.producto.save(update_fields=['activo'])
        with a_las(9, 0), self.assertRaises(services.ReglaNegocioError):
            services.crear_pedido(self.trabajador, self.producto.pk)
        self.assertFalse(Pedido.objects.exists())
        self.assertFalse(Historial.objects.exists())

    def test_rechaza_producto_fuera_del_menu(self) -> None:
        """Rechaza productos activos que no est?n en el men? publicado."""
        producto = Producto.objects.create(nombre='Otro almuerzo', precio=4000)
        with a_las(9, 0), self.assertRaises(services.ReglaNegocioError):
            services.crear_pedido(self.trabajador, producto.pk)
        self.assertFalse(Pedido.objects.exists())

    def test_rechaza_menu_no_publicado(self) -> None:
        """Impide pedir cuando el men? del d?a no est? publicado."""
        Menu.objects.update(publicado=False)
        with a_las(9, 0), self.assertRaises(services.ReglaNegocioError):
            services.crear_pedido(self.trabajador, self.producto.pk)
        self.assertFalse(Pedido.objects.exists())

    def test_revierte_creacion_si_falla_historial(self) -> None:
        """Revierte pedido y detalle si falla la auditor?a de creaci?n."""
        with a_las(9, 0), patch(
            'pedidos.services.Historial.objects.create',
            side_effect=IntegrityError('Fallo simulado de auditoría'),
        ):
            with self.assertRaisesMessage(
                services.ReglaNegocioError, 'No se pudo guardar el pedido',
            ):
                services.crear_pedido(self.trabajador, self.producto.pk)
        self.assertFalse(Pedido.objects.exists())
        self.assertFalse(DetallePedido.objects.exists())
        self.assertFalse(Historial.objects.exists())

    def test_revierte_cancelacion_si_falla_historial(self) -> None:
        """Conserva el estado activo si falla la auditor?a de cancelaci?n."""
        with a_las(9, 0):
            pedido = services.crear_pedido(self.trabajador, self.producto.pk)
            with patch(
                'pedidos.services.Historial.objects.create',
                side_effect=IntegrityError('Fallo simulado de auditoría'),
            ):
                with self.assertRaisesMessage(
                    services.ReglaNegocioError, 'El pedido sigue activo',
                ):
                    services.cancelar_pedido(self.trabajador, pedido.pk)
        pedido.refresh_from_db()
        self.assertEqual(pedido.estado, 'activo')
        self.assertEqual(
            list(Historial.objects.filter(pedido=pedido)
                 .values_list('accion', flat=True)),
            ['creado'],
        )

    def test_cancelado_permanece_y_permite_nuevo_pedido(self) -> None:
        """Conserva el cancelado y permite una nueva solicitud activa."""
        with a_las(9, 0):
            anterior = services.crear_pedido(self.trabajador, self.producto.pk)
            services.cancelar_pedido(self.trabajador, anterior.pk)
            nuevo = services.crear_pedido(self.trabajador, self.producto.pk)
        anterior.refresh_from_db()
        self.assertEqual(anterior.estado, 'cancelado')
        self.assertNotEqual(anterior.pk, nuevo.pk)
        self.assertEqual(Pedido.objects.count(), 2)
        self.assertEqual(Historial.objects.filter(pedido=anterior).count(), 2)

    def test_historial_solo_muestra_pedidos_propios(self) -> None:
        """Incluye cancelados propios y excluye pedidos ajenos."""
        with a_las(9, 0):
            propio = services.crear_pedido(self.trabajador, self.producto.pk)
            ajeno = services.crear_pedido(self.otro, self.producto.pk)
            services.cancelar_pedido(self.trabajador, propio.pk)
            self.client.force_login(self.trabajador)
            respuesta = self.client.get(reverse('historial'))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(list(respuesta.context['pedidos']), [propio])
        self.assertNotIn(ajeno, respuesta.context['pedidos'])
        self.assertContains(respuesta, 'Cancelado')


class MenuDemoTests(TestCase):
    """Comprueba carga repetible, recuperación y rollback del comando."""

    def ejecutar_menu(self) -> None:
        """Publica para la fecha fija sin depender del reloj real."""
        with patch(
            'pedidos.management.commands.menu_demo.ahora',
            return_value=datetime(2026, 12, 1, 9, tzinfo=TZ),
        ):
            call_command('menu_demo', stdout=StringIO())

    def test_repetir_no_duplica_registros(self) -> None:
        """Comprueba que dos cargas conservan las mismas cantidades."""
        self.ejecutar_menu()
        self.ejecutar_menu()
        self.assertEqual(Menu.objects.count(), 1)
        self.assertEqual(Producto.objects.count(), len(PRODUCTOS))
        self.assertEqual(MenuProducto.objects.count(), len(PRODUCTOS))
        self.assertTrue(Menu.objects.get().publicado)

    def test_recupera_menu_publicado_vacio(self) -> None:
        """Completa un men? vac?o dejado por una ejecuci?n anterior."""
        menu = Menu.objects.create(fecha=DIA, publicado=True)
        self.ejecutar_menu()
        menu.refresh_from_db()
        self.assertTrue(menu.publicado)
        self.assertEqual(menu.productos.filter(activo=True).count(), 3)

    def test_error_no_deja_menu_ni_productos_parciales(self) -> None:
        """Revierte la carga tras fallar la creaci?n del segundo producto."""
        crear_producto = Producto.objects.get_or_create
        with patch(
            'pedidos.management.commands.menu_demo.'
            'Producto.objects.get_or_create',
            wraps=crear_producto,
            side_effect=[DEFAULT, IntegrityError('Fallo simulado')],
        ):
            with self.assertRaises(CommandError):
                self.ejecutar_menu()
        self.assertFalse(Menu.objects.exists())
        self.assertFalse(MenuProducto.objects.exists())
        self.assertFalse(Producto.objects.exists())

    def test_no_reactiva_producto_deshabilitado(self) -> None:
        """Omite el producto inactivo y conserva su estado."""
        producto = Producto.objects.create(
            nombre=PRODUCTOS[0][0], categoria='fondos',
            precio=4500, activo=False,
        )
        self.ejecutar_menu()
        producto.refresh_from_db()
        self.assertFalse(producto.activo)
        self.assertFalse(
            MenuProducto.objects.filter(producto=producto).exists(),
        )
        self.assertEqual(Menu.objects.get().productos.count(), 2)

    def test_no_publica_sin_productos_activos(self) -> None:
        """Rechaza la publicaci?n si todos los productos est?n inactivos."""
        for nombre, descripcion, precio in PRODUCTOS:
            Producto.objects.create(
                nombre=nombre, categoria='fondos', descripcion=descripcion,
                precio=precio, activo=False,
            )
        with self.assertRaisesMessage(
            CommandError, 'No hay productos activos',
        ):
            self.ejecutar_menu()
        self.assertFalse(Menu.objects.exists())
        self.assertFalse(Producto.objects.filter(activo=True).exists())

    def test_respeta_unicidad_por_nombre_y_categoria(self) -> None:
        """Distingue productos con el mismo nombre en otra categor?a."""
        Producto.objects.create(
            nombre=PRODUCTOS[0][0], categoria='inicio', precio=1000,
        )
        self.ejecutar_menu()
        self.assertEqual(Producto.objects.count(), 4)
        self.assertEqual(Menu.objects.get().productos.count(), 3)


class FormulariosProductoTests(TestCase):
    """Comprueba los campos recuperados y las restricciones del catálogo."""

    def test_formulario_rechaza_precio_negativo(self) -> None:
        """Valida el precio m?nimo en el formulario existente."""
        formulario = ProductoForm(data={
            'nombre': 'Almuerzo', 'precio': '-1', 'categoria': 'fondos',
        })
        self.assertFalse(formulario.is_valid())
        self.assertIn('precio', formulario.errors)

    def test_formulario_guarda_campos_y_permite_edicion(self) -> None:
        """Guarda campos y comprueba duplicados al crear y editar."""
        datos = {
            'nombre': 'Almuerzo', 'precio': '4000', 'categoria': 'fondos',
            'imagen': 'images/almuerzo.jpg', 'descripcion': 'Ejemplo ficticio',
        }
        formulario = ProductoForm(data=datos)
        self.assertTrue(formulario.is_valid(), formulario.errors)
        producto = formulario.save()
        self.assertEqual(producto.categoria, 'fondos')
        self.assertEqual(producto.imagen, 'images/almuerzo.jpg')
        edicion = ProductoForm(data=datos, instance=producto)
        self.assertTrue(edicion.is_valid(), edicion.errors)
        duplicado = ProductoForm(data=datos)
        self.assertFalse(duplicado.is_valid())
        self.assertIn('nombre', duplicado.errors)

    def test_base_de_datos_rechaza_precio_negativo(self) -> None:
        """Comprueba la restricci?n SQL sin depender del formulario."""
        with self.assertRaises(IntegrityError), transaction.atomic():
            Producto.objects.create(nombre='Precio inválido', precio=-1)
        self.assertFalse(Producto.objects.exists())
