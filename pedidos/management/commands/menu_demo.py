"""Carga productos de ejemplo y publica el menú de hoy.

Uso:  python manage.py menu_demo
"""
from django.core.management.base import BaseCommand

from pedidos.models import Menu, MenuProducto, Producto
from pedidos.services import ahora

PRODUCTOS = [
    ('Pollo al horno con arroz', 'Pollo acompañado de arroz y ensalada.', 4500),
    ('Pastel de choclo', 'Porción individual con ensalada.', 4800),
    ('Ensalada vegetariana', 'Verduras frescas y legumbres.', 4200),
]


class Command(BaseCommand):
    help = 'Crea productos de ejemplo y publica el menú del día'

    def handle(self, *args, **options):
        hoy = ahora().date()
        menu, _ = Menu.objects.get_or_create(fecha=hoy, defaults={'publicado': True})
        if not menu.publicado:
            menu.publicado = True
            menu.save(update_fields=['publicado'])

        for nombre, descripcion, precio in PRODUCTOS:
            producto, _ = Producto.objects.get_or_create(
                nombre=nombre, defaults={'descripcion': descripcion, 'precio': precio})
            MenuProducto.objects.get_or_create(menu=menu, producto=producto)

        self.stdout.write(self.style.SUCCESS(f'Menú del {hoy} publicado con {len(PRODUCTOS)} productos.'))
