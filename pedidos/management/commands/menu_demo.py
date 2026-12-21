"""Carga productos de ejemplo y publica un menú completo de forma atómica."""

from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, transaction

from pedidos.models import Menu, MenuProducto, Producto
from pedidos.services import ahora

PRODUCTOS = [
    ('Pollo al horno con arroz', 'Pollo acompañado de arroz y ensalada.', 4500),
    ('Pastel de choclo', 'Porción individual con ensalada.', 4800),
    ('Ensalada vegetariana', 'Verduras frescas y legumbres.', 4200),
]


class Command(BaseCommand):
    """Permite repetir la carga sin duplicar ni reactivar productos."""

    help = 'Crea productos de ejemplo y publica el menú del día'

    def handle(self, *args, **options) -> None:
        """Crea menú, productos y asociaciones; revierte todo si falla.

        Raises:
            CommandError: Si no hay productos activos o falla la base de datos.
        """
        hoy = ahora().date()
        try:
            with transaction.atomic():
                menu, _ = Menu.objects.get_or_create(fecha=hoy)
                # Serializa dos ejecuciones que intenten llenar el mismo menú.
                menu = Menu.objects.select_for_update().get(pk=menu.pk)
                for nombre, descripcion, precio in PRODUCTOS:
                    producto, _ = Producto.objects.get_or_create(
                        nombre=nombre,
                        categoria='fondos',
                        defaults={
                            'descripcion': descripcion,
                            'precio': precio,
                            'imagen': '',
                            'activo': True,
                        },
                    )
                    if producto.activo:
                        MenuProducto.objects.get_or_create(
                            menu=menu, producto=producto,
                        )

                cantidad = menu.productos.filter(activo=True).count()
                if cantidad == 0:
                    raise CommandError(
                        'No hay productos activos para publicar el menú. '
                        'Revisa el catálogo; no se reactivaron productos.',
                    )
                menu.publicado = True
                menu.save(update_fields=['publicado'])
        except DatabaseError as error:
            raise CommandError(
                'No se pudo completar el menú. Se revirtieron los cambios.',
            ) from error

        self.stdout.write(self.style.SUCCESS(
            f'Menú del {hoy} publicado con {cantidad} productos activos.',
        ))
