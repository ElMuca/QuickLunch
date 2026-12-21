"""Administración básica de productos, menús, pedidos y auditoría."""

from django.contrib import admin

from .models import (
    DetallePedido, Historial, Menu, MenuProducto, Pedido, Producto,
)


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    """Permite consultar y habilitar productos del catálogo."""

    list_display = ('nombre', 'precio', 'activo')
    list_filter = ('activo',)
    search_fields = ('nombre',)


class MenuProductoInline(admin.TabularInline):
    """Edita asociaciones desde el menú."""

    model = MenuProducto
    extra = 3


@admin.register(Menu)
class MenuAdmin(admin.ModelAdmin):
    """Gestiona la publicación y productos de cada fecha."""

    list_display = ('fecha', 'publicado')
    list_filter = ('publicado',)
    inlines = [MenuProductoInline]


class DetallePedidoInline(admin.TabularInline):
    """Muestra los almuerzos asociados al pedido."""

    model = DetallePedido
    extra = 0


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    """Permite consultar solicitudes por fecha y estado."""

    list_display = (
        'id', 'trabajador', 'fecha_servicio', 'estado', 'creado_en',
    )
    list_filter = ('estado', 'fecha_servicio')
    inlines = [DetallePedidoInline]


@admin.register(Historial)
class HistorialAdmin(admin.ModelAdmin):
    """Consulta las acciones registradas por los servicios."""

    list_display = ('fecha_hora', 'usuario', 'pedido', 'accion')
    list_filter = ('accion',)
