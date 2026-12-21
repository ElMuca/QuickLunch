"""Modelos de productos, menús, pedidos y su auditoría."""

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


class Producto(models.Model):
    """Almuerzo disponible en el catálogo, incluso si está deshabilitado."""

    CATEGORIAS = [
        ('inicio', 'Plato de entrada'),
        ('fondos', 'Plato de fondo'),
        ('postres', 'Postre'),
        ('bebidas', 'Bebida'),
    ]

    nombre = models.CharField(max_length=100)
    descripcion = models.CharField(max_length=200, blank=True)
    precio = models.DecimalField(
        max_digits=8, decimal_places=2, validators=[MinValueValidator(0)],
    )
    categoria = models.CharField(
        max_length=20, choices=CATEGORIAS, default='inicio',
    )
    imagen = models.CharField(max_length=200, blank=True)
    activo = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(precio__gte=0), name='producto_precio_no_negativo',
            ),
            models.UniqueConstraint(
                fields=['nombre', 'categoria'],
                name='producto_nombre_categoria_unico',
            ),
        ]

    def __str__(self) -> str:
        """Devuelve el nombre para formularios y administración."""
        return self.nombre


class Menu(models.Model):
    """Oferta de productos para una fecha única."""

    fecha = models.DateField(unique=True)
    publicado = models.BooleanField(default=False)
    productos = models.ManyToManyField(Producto, through='MenuProducto')

    def __str__(self) -> str:
        """Identifica el menú por su fecha de servicio."""
        return str(self.fecha)


class MenuProducto(models.Model):
    """Asocia un producto al menú sin repetirlo."""

    menu = models.ForeignKey(Menu, on_delete=models.CASCADE)
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['menu', 'producto'], name='menu_producto_unico',
            ),
        ]


class Pedido(models.Model):
    """Solicitud del trabajador; se conserva después de cancelarse."""

    ESTADOS = [('activo', 'Activo'), ('cancelado', 'Cancelado')]
    trabajador = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
    )
    fecha_servicio = models.DateField()
    creado_en = models.DateTimeField(auto_now_add=True)
    estado = models.CharField(
        max_length=10, choices=ESTADOS, default='activo',
    )

    class Meta:
        # MariaDB no crea esta restricción condicional. El servicio bloquea
        # al trabajador y comprueba duplicados dentro de la transacción.
        constraints = [
            models.UniqueConstraint(
                fields=['trabajador', 'fecha_servicio'],
                condition=Q(estado='activo'),
                name='pedido_activo_unico_por_dia',
            ),
        ]


class DetallePedido(models.Model):
    """Producto y cantidad solicitados en un pedido."""

    pedido = models.ForeignKey(
        Pedido, on_delete=models.CASCADE, related_name='detalles',
    )
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)
    cantidad = models.PositiveIntegerField(default=1)


class Historial(models.Model):
    """Registra acciones; admite eventos sin pedido según la migración 0003."""

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
    )
    pedido = models.ForeignKey(
        Pedido, on_delete=models.PROTECT, null=True, blank=True,
    )
    accion = models.CharField(max_length=30)
    detalle = models.CharField(max_length=150, blank=True)
    fecha_hora = models.DateTimeField(auto_now_add=True)
