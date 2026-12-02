"""Reglas de negocio de QuickLunch.

Toda la lógica de pedidos vive aquí para que las vistas queden simples
y las pruebas puedan controlar la hora parchando la función `ahora()`.
"""
from datetime import time

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import DetallePedido, Historial, Menu, Pedido

HORA_LIMITE_PEDIDO = time(11, 0)        # se puede pedir hasta las 10:59
HORA_LIMITE_CANCELACION = time(10, 30)  # se puede cancelar hasta las 10:29


class ReglaNegocioError(Exception):
    """Error que se muestra al trabajador como mensaje."""


def hora_demo():
    """Hora simulada configurada en settings (por ejemplo '10:15') o None."""
    return getattr(settings, 'QUICKLUNCH_HORA_DEMO', None) or None


def ahora():
    """Fecha y hora actual en la zona horaria del proyecto (Chile).

    Si QUICKLUNCH_HORA_DEMO está definida, se usa la fecha de hoy con esa
    hora, para poder mostrar las reglas de horario en una presentación.
    """
    momento = timezone.localtime()
    simulada = hora_demo()
    if simulada:
        hora, minuto = (int(x) for x in simulada.split(':'))
        momento = momento.replace(hour=hora, minute=minuto, second=0, microsecond=0)
    return momento


def menu_del_dia(fecha):
    return (
        Menu.objects.filter(fecha=fecha, publicado=True)
        .prefetch_related('productos')
        .first()
    )


def pedido_activo(usuario, fecha):
    return (
        Pedido.objects.filter(trabajador=usuario, fecha_servicio=fecha, estado='activo')
        .prefetch_related('detalles__producto')
        .first()
    )


def puede_cancelar(pedido, momento=None):
    momento = momento or ahora()
    return (
        pedido.estado == 'activo'
        and pedido.fecha_servicio >= momento.date()
        and not (pedido.fecha_servicio == momento.date()
                 and momento.time() >= HORA_LIMITE_CANCELACION)
    )


def crear_pedido(usuario, producto_id):
    momento = ahora()
    hoy = momento.date()

    if momento.time() >= HORA_LIMITE_PEDIDO:
        raise ReglaNegocioError('Los pedidos se reciben solo antes de las 11:00.')

    try:
        producto_id = int(producto_id)
    except (TypeError, ValueError):
        raise ReglaNegocioError('Debes elegir un almuerzo válido.')

    menu = menu_del_dia(hoy)
    if menu is None:
        raise ReglaNegocioError('Todavía no hay un menú publicado para hoy.')

    producto = menu.productos.filter(pk=producto_id, activo=True).first()
    if producto is None:
        raise ReglaNegocioError('Ese almuerzo no está en el menú de hoy.')

    try:
        with transaction.atomic():
            # Bloquea la fila del usuario: si hace doble clic, la segunda
            # petición espera a la primera y luego ve el pedido ya creado.
            get_user_model().objects.select_for_update().get(pk=usuario.pk)

            if Pedido.objects.filter(trabajador=usuario, fecha_servicio=hoy,
                                     estado='activo').exists():
                raise ReglaNegocioError('Ya tienes un pedido activo para hoy.')

            pedido = Pedido.objects.create(trabajador=usuario, fecha_servicio=hoy)
            DetallePedido.objects.create(pedido=pedido, producto=producto, cantidad=1)
            Historial.objects.create(usuario=usuario, pedido=pedido, accion='creado')
    except IntegrityError:
        raise ReglaNegocioError('Ya tienes un pedido activo para hoy.')

    return pedido


def cancelar_pedido(usuario, pedido_id):
    momento = ahora()

    with transaction.atomic():
        # Filtrar por trabajador evita que alguien cancele pedidos ajenos.
        pedido = (
            Pedido.objects.select_for_update()
            .filter(pk=pedido_id, trabajador=usuario)
            .first()
        )
        if pedido is None:
            raise ReglaNegocioError('Pedido no encontrado.')
        if pedido.estado != 'activo':
            raise ReglaNegocioError('Este pedido ya estaba cancelado.')
        if not puede_cancelar(pedido, momento):
            raise ReglaNegocioError('Los pedidos solo se pueden cancelar antes de las 10:30.')

        # No se borra: queda en el historial como cancelado.
        pedido.estado = 'cancelado'
        pedido.save(update_fields=['estado'])
        Historial.objects.create(usuario=usuario, pedido=pedido, accion='cancelado')

    return pedido
