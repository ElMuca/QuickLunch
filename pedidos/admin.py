from django.contrib import admin

from .models import DetallePedido, Historial, Menu, MenuProducto, Pedido, Producto


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'precio', 'activo')
    list_filter = ('activo',)
    search_fields = ('nombre',)


class MenuProductoInline(admin.TabularInline):
    model = MenuProducto
    extra = 3


@admin.register(Menu)
class MenuAdmin(admin.ModelAdmin):
    list_display = ('fecha', 'publicado')
    list_filter = ('publicado',)
    inlines = [MenuProductoInline]


class DetallePedidoInline(admin.TabularInline):
    model = DetallePedido
    extra = 0


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ('id', 'trabajador', 'fecha_servicio', 'estado', 'creado_en')
    list_filter = ('estado', 'fecha_servicio')
    inlines = [DetallePedidoInline]


@admin.register(Historial)
class HistorialAdmin(admin.ModelAdmin):
    list_display = ('fecha_hora', 'usuario', 'pedido', 'accion')
    list_filter = ('accion',)
