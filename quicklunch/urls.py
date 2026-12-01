from django.contrib import admin
from django.urls import path

from pedidos import views


urlpatterns = [
    path('', views.menus, name='menus'),
    path('ingresar/', views.iniciar_sesion, name='login'),
    path('salir/', views.cerrar_sesion, name='logout'),
    path('inicio/', views.categoria, {'categoria': 'inicio', 'plantilla': 'inicio.html'}, name='inicio'),
    path('fondos/', views.categoria, {'categoria': 'fondos', 'plantilla': 'fondos.html'}, name='fondos'),
    path('postres/', views.categoria, {'categoria': 'postres', 'plantilla': 'postres.html'}, name='postres'),
    path('bebidas/', views.categoria, {'categoria': 'bebidas', 'plantilla': 'bebidas.html'}, name='bebidas'),
    path('menus/<int:menu_id>/', views.menus, name='menu_publicado'),
    path('gestion/productos/', views.productos, name='productos'),
    path('gestion/productos/agregar/', views.guardar_producto, name='agregar_producto'),
    path('gestion/productos/<int:producto_id>/editar/', views.guardar_producto, name='editar_producto'),
    path('gestion/productos/<int:producto_id>/deshabilitar/', views.deshabilitar_producto, name='deshabilitar_producto'),
    path('gestion/menus/', views.gestionar_menus, name='gestionar_menus'),
    path('gestion/menus/crear/', views.guardar_menu, name='crear_menu'),
    path('gestion/menus/<int:menu_id>/editar/', views.guardar_menu, name='editar_menu'),
    path('gestion/menus/<int:menu_id>/publicar/', views.publicar_menu, name='publicar_menu'),
    path('gestion/historial/', views.historial, name='historial'),
    path('admin/', admin.site.urls),
]
