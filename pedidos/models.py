from django.conf import settings
from django.db import models
from django.db.models import Q

class Producto(models.Model):
    nombre = models.CharField(max_length=100)
    descripcion = models.CharField(max_length=200, blank=True)
    precio = models.DecimalField(max_digits=8, decimal_places=2)
    activo = models.BooleanField(default=True)

    def __str__(self):
        return self.nombre

class Menu(models.Model):
    fecha = models.DateField(unique=True)
    publicado = models.BooleanField(default=False)
    productos = models.ManyToManyField(Producto, through='MenuProducto')

    def __str__(self):
        return str(self.fecha)

class MenuProducto(models.Model):
    menu = models.ForeignKey(Menu, on_delete=models.CASCADE)
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['menu', 'producto'], name='menu_producto_unico')]

class Pedido(models.Model):
    ESTADOS = [('activo', 'Activo'), ('cancelado', 'Cancelado')]
    trabajador = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    fecha_servicio = models.DateField()
    creado_en = models.DateTimeField(auto_now_add=True)
    estado = models.CharField(max_length=10, choices=ESTADOS, default='activo')

    class Meta:
        constraints = [models.UniqueConstraint(fields=['trabajador', 'fecha_servicio'], condition=Q(estado='activo'), name='pedido_activo_unico_por_dia')]

class DetallePedido(models.Model):
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name='detalles')
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)
    cantidad = models.PositiveIntegerField(default=1)

class Historial(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    pedido = models.ForeignKey(Pedido, on_delete=models.PROTECT)
    accion = models.CharField(max_length=30)
    fecha_hora = models.DateTimeField(auto_now_add=True)
