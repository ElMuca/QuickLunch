from django.contrib.auth.models import Group, Permission, User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Historial, Menu, Producto


class ModuloMenusTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.administrador = User.objects.create_user(username='admin_menus', password='Clave-prueba-123')
        cls.trabajador = User.objects.create_user(username='trabajador')
        grupo = Group.objects.create(name='Administradores de menús')
        permisos = Permission.objects.filter(
            content_type__app_label='pedidos',
            codename__in=[
                'view_producto', 'add_producto', 'change_producto',
                'view_menu', 'add_menu', 'change_menu', 'view_historial',
            ],
        )
        grupo.permissions.set(permisos)
        cls.administrador.groups.add(grupo)

    def test_administrador_crea_edita_y_publica_con_historial(self):
        respuesta = self.client.post(reverse('login'), {
            'username': 'admin_menus', 'password': 'Clave-prueba-123',
        })
        self.assertRedirects(respuesta, reverse('menus'))

        datos_producto = {'nombre': 'Jugo de naranja', 'precio': '1500', 'categoria': 'bebidas'}
        respuesta = self.client.post(reverse('agregar_producto'), datos_producto)
        self.assertRedirects(respuesta, reverse('productos'))
        producto = Producto.objects.get(nombre='Jugo de naranja')
        datos_producto['precio'] = '1600'
        respuesta = self.client.post(reverse('editar_producto', args=[producto.pk]), datos_producto)
        self.assertRedirects(respuesta, reverse('productos'))
        producto.refresh_from_db()
        self.assertEqual(producto.precio, 1600)

        fecha = timezone.localdate()
        respuesta = self.client.post(reverse('crear_menu'), {
            'fecha': fecha.isoformat(), 'productos': [producto.pk],
        })
        self.assertRedirects(respuesta, reverse('gestionar_menus'))
        menu = Menu.objects.get(fecha=fecha)
        self.assertFalse(menu.publicado)
        self.assertTrue(menu.productos.filter(pk=producto.pk).exists())

        respuesta = self.client.post(reverse('publicar_menu', args=[menu.pk]))
        self.assertRedirects(respuesta, reverse('gestionar_menus'))
        menu.refresh_from_db()
        self.assertTrue(menu.publicado)
        for accion in ['Menú creado', 'Menú publicado']:
            registro = Historial.objects.get(accion=accion, usuario=self.administrador)
            self.assertIsNotNone(registro.fecha_hora)
            self.assertEqual(registro.detalle, fecha.isoformat())
        self.assertContains(self.client.get(reverse('historial')), 'Menú publicado')
        self.assertRedirects(self.client.post(reverse('logout')), reverse('login'))

        self.client.force_login(self.trabajador)
        self.assertContains(self.client.get(reverse('menus')), producto.nombre)
        self.assertContains(self.client.get(reverse('bebidas')), producto.nombre)

    def test_producto_rechaza_precio_negativo_nombre_vacio_y_duplicado(self):
        self.client.force_login(self.administrador)
        Producto.objects.create(nombre='Ensalada', precio=1000, categoria='inicio')
        casos = [
            ({'nombre': 'Sopa', 'precio': '-1'}, 'precio'),
            ({'nombre': '', 'precio': '1000'}, 'nombre'),
            ({'nombre': '  ensalada  ', 'precio': '1500'}, 'nombre'),
        ]
        for datos, campo in casos:
            with self.subTest(datos=datos):
                datos['categoria'] = 'inicio'
                respuesta = self.client.post(reverse('agregar_producto'), datos)
                self.assertEqual(respuesta.status_code, 200)
                self.assertIn(campo, respuesta.context['form'].errors)
        self.assertEqual(Producto.objects.count(), 1)

    def test_restringe_al_trabajador_y_rechaza_productos_deshabilitados(self):
        disponible = Producto.objects.create(nombre='Agua', precio=800, categoria='bebidas')
        deshabilitado = Producto.objects.create(nombre='Limonada', precio=1000, categoria='bebidas')
        borrador = Menu.objects.create(fecha='2026-11-20')
        borrador.productos.add(deshabilitado)

        self.client.force_login(self.trabajador)
        self.assertEqual(self.client.get(reverse('menu_publicado', args=[borrador.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('crear_menu')).status_code, 403)
        self.assertEqual(self.client.post(reverse('agregar_producto')).status_code, 403)
        self.assertEqual(self.client.post(reverse('deshabilitar_producto', args=[disponible.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse('historial')).status_code, 403)

        self.client.force_login(self.administrador)
        self.assertRedirects(
            self.client.post(reverse('deshabilitar_producto', args=[deshabilitado.pk])),
            reverse('productos'),
        )
        deshabilitado.refresh_from_db()
        self.assertFalse(deshabilitado.activo)
        respuesta = self.client.post(reverse('crear_menu'), {
            'fecha': '2026-11-21', 'productos': [disponible.pk, deshabilitado.pk],
        })
        self.assertIn('productos', respuesta.context['form'].errors)
        self.assertFalse(Menu.objects.filter(fecha='2026-11-21').exists())
        self.client.post(reverse('publicar_menu', args=[borrador.pk]))
        borrador.refresh_from_db()
        self.assertFalse(borrador.publicado)

        respuesta = self.client.post(reverse('editar_menu', args=[borrador.pk]), {
            'fecha': '2026-11-20', 'productos': [disponible.pk],
        })
        self.assertRedirects(respuesta, reverse('gestionar_menus'))
        self.assertEqual(list(borrador.productos.all()), [disponible])
        self.client.force_login(self.trabajador)
        self.assertNotContains(self.client.get(reverse('bebidas')), deshabilitado.nombre)
