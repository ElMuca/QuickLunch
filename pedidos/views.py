"""Vistas autenticadas de pedidos; las reglas se delegan a los servicios."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .models import Pedido
from .services import (
    ReglaNegocioError, ahora, cancelar_pedido, crear_pedido,
    menu_del_dia, pedido_activo, puede_cancelar,
)


@login_required
def index(request: HttpRequest) -> HttpResponse:
    """Muestra el menú activo y el pedido del trabajador para hoy."""
    momento = ahora()
    hoy = momento.date()
    menu = menu_del_dia(hoy)
    productos = menu.productos.filter(activo=True) if menu else []
    pedido = pedido_activo(request.user, hoy)

    return render(request, 'index.html', {
        'hoy': hoy,
        'productos': productos,
        'pedido': pedido,
        'detalle': pedido.detalles.all()[0] if pedido else None,
        'puede_cancelar': bool(pedido) and puede_cancelar(pedido, momento),
    })


@login_required
@require_POST
def crear(request: HttpRequest) -> HttpResponse:
    """Solicita la creación y muestra el resultado al trabajador."""
    try:
        crear_pedido(request.user, request.POST.get('producto'))
        messages.success(request, 'Pedido confirmado. ¡Buen provecho!')
    except ReglaNegocioError as error:
        messages.error(request, str(error))
    return redirect('index')


@login_required
@require_POST
def cancelar(request: HttpRequest, pedido_id: int) -> HttpResponse:
    """Cancela mediante el servicio que comprueba propietario y horario."""
    try:
        cancelar_pedido(request.user, pedido_id)
        messages.success(
            request, 'Pedido cancelado. Quedó registrado en tu historial.',
        )
    except ReglaNegocioError as error:
        messages.error(request, str(error))

    destino = (
        'historial' if request.POST.get('volver') == 'historial' else 'index'
    )
    return redirect(destino)


@login_required
def historial(request: HttpRequest) -> HttpResponse:
    """Muestra pedidos activos y cancelados solamente del usuario conectado."""
    momento = ahora()
    pedidos = (
        Pedido.objects.filter(trabajador=request.user)
        .prefetch_related('detalles__producto')
        .order_by('-fecha_servicio', '-creado_en')
    )
    for pedido in pedidos:
        pedido.cancelable = puede_cancelar(pedido, momento)

    return render(request, 'historial.html', {'pedidos': pedidos})
