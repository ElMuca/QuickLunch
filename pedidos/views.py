from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import MenuForm, ProductoForm
from .models import Historial, Menu, Producto


def iniciar_sesion(request):
    if request.user.is_authenticated:
        return redirect('menus')

    form = AuthenticationForm(request, data=request.POST if request.method == 'POST' else None)
    if form.is_valid():
        login(request, form.get_user())
        return redirect('menus')
    return render(request, 'login.html', {'form': form})


@login_required
@require_POST
def cerrar_sesion(request):
    logout(request)
    return redirect('login')


@login_required
def categoria(request, categoria, plantilla):
    platos = Producto.objects.filter(categoria=categoria, activo=True).order_by('nombre')
    return render(request, plantilla, {'platos': platos})


@login_required
def menus(request, menu_id=None):
    publicados = Menu.objects.filter(publicado=True).order_by('-fecha')
    if menu_id is None:
        menu = publicados.filter(fecha=timezone.localdate()).first()
    else:
        menu = get_object_or_404(publicados, pk=menu_id)

    platos = []
    if menu:
        platos = menu.productos.filter(activo=True).order_by('categoria', 'nombre')
    return render(request, 'menus.html', {'menus': publicados, 'menu': menu, 'platos': platos})


@login_required
@permission_required('pedidos.view_producto', raise_exception=True)
def productos(request):
    lista = Producto.objects.order_by('categoria', 'nombre')
    return render(request, 'productos.html', {'productos': lista})


@login_required
def guardar_producto(request, producto_id=None):
    producto = None
    titulo = 'Agregar producto'
    permiso = 'pedidos.add_producto'
    if producto_id is not None:
        titulo = 'Editar producto'
        permiso = 'pedidos.change_producto'
    if not request.user.has_perm(permiso):
        raise PermissionDenied
    if producto_id is not None:
        producto = get_object_or_404(Producto, pk=producto_id)

    form = ProductoForm(request.POST if request.method == 'POST' else None, instance=producto)
    if form.is_valid():
        try:
            if producto is None:
                form.save()
            else:
                producto_editado = form.save(commit=False)
                # El formulario edita estos campos. El estado se actualiza en su propia vista.
                producto_editado.save(update_fields=ProductoForm.Meta.fields)
        except IntegrityError:
            form.add_error('nombre', 'Ya existe un producto con ese nombre en esta categoría.')
        else:
            messages.success(request, 'Producto guardado.')
            return redirect('productos')
    return render(request, 'formulario.html', {'form': form, 'titulo': titulo, 'volver': 'productos'})


@login_required
@permission_required('pedidos.change_producto', raise_exception=True)
@require_POST
def deshabilitar_producto(request, producto_id):
    # El cambio y su registro se guardan juntos.
    with transaction.atomic():
        producto = get_object_or_404(Producto.objects.select_for_update(), pk=producto_id)
        if producto.activo:
            producto.activo = False
            producto.save(update_fields=['activo'])
            Historial.objects.create(
                usuario=request.user, accion='Producto deshabilitado', detalle=producto.nombre,
            )
            messages.success(request, 'Producto deshabilitado.')
    return redirect('productos')


@login_required
@permission_required('pedidos.view_menu', raise_exception=True)
def gestionar_menus(request):
    lista = Menu.objects.order_by('-fecha')
    return render(request, 'gestionar_menus.html', {'menus': lista})


@login_required
def guardar_menu(request, menu_id=None):
    menu = None
    titulo = 'Crear menú'
    permiso = 'pedidos.add_menu'
    if menu_id is not None:
        titulo = 'Editar borrador'
        permiso = 'pedidos.change_menu'
    if not request.user.has_perm(permiso):
        raise PermissionDenied
    if menu_id is not None:
        menu = get_object_or_404(Menu, pk=menu_id, publicado=False)

    form = MenuForm(request.POST if request.method == 'POST' else None, instance=menu)
    if form.is_valid():
        try:
            with transaction.atomic():
                if menu_id is not None:
                    get_object_or_404(Menu.objects.select_for_update(), pk=menu_id, publicado=False)

                # Bloquea los productos hasta guardar el menú y sus asociaciones.
                ids = [producto.pk for producto in form.cleaned_data['productos']]
                productos = list(Producto.objects.select_for_update().filter(pk__in=ids).order_by('pk'))
                if len(productos) != len(ids) or any(not producto.activo for producto in productos):
                    form.add_error('productos', 'Todos los productos seleccionados deben estar disponibles.')
                else:
                    menu_guardado = form.save()
                    Historial.objects.create(
                        usuario=request.user,
                        accion='Menú creado' if menu_id is None else 'Borrador editado',
                        detalle=menu_guardado.fecha.isoformat(),
                    )
        except IntegrityError:
            form.add_error('fecha', 'Ya existe un menú para esa fecha.')

        if not form.errors:
            messages.success(request, 'Borrador guardado.')
            return redirect('gestionar_menus')
    return render(request, 'formulario.html', {'form': form, 'titulo': titulo, 'volver': 'gestionar_menus'})


@login_required
@permission_required('pedidos.change_menu', raise_exception=True)
@require_POST
def publicar_menu(request, menu_id):
    with transaction.atomic():
        menu = get_object_or_404(Menu.objects.select_for_update(), pk=menu_id)
        if menu.publicado:
            return redirect('gestionar_menus')

        productos = list(menu.productos.select_for_update().order_by('pk'))
        if not productos or any(not producto.activo for producto in productos):
            messages.error(request, 'El borrador debe tener productos disponibles. Edítalo antes de publicar.')
            return redirect('gestionar_menus')

        menu.publicado = True
        menu.save(update_fields=['publicado'])
        Historial.objects.create(usuario=request.user, accion='Menú publicado', detalle=menu.fecha.isoformat())
        messages.success(request, 'Menú publicado.')
    return redirect('gestionar_menus')


@login_required
@permission_required('pedidos.view_historial', raise_exception=True)
def historial(request):
    registros = Historial.objects.select_related('usuario').order_by('-fecha_hora', '-pk')
    return render(request, 'historial.html', {'registros': registros})
