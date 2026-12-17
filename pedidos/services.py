"""Reglas de negocio y transacciones de pedidos y cancelaciones."""

from datetime import date, datetime, time

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import DetallePedido, Historial, Menu, Pedido

# Los límites se excluyen: 10:59:59 y 10:29:59 todavía son válidos.
HORA_LIMITE_PEDIDO = time(11, 0)
HORA_LIMITE_CANCELACION = time(10, 30)


class ReglaNegocioError(Exception):
    """Error que se muestra al trabajador como mensaje."""


def hora_demo() -> str | None:
    """Hora simulada configurada en settings (por ejemplo '10:15') o None."""
    return getattr(settings, 'QUICKLUNCH_HORA_DEMO', None) or None


def ahora() -> datetime:
    """Fecha y hora actual en la zona horaria del proyecto (Chile).

    Si QUICKLUNCH_HORA_DEMO está definida, se usa la fecha de hoy con esa
    hora, para poder mostrar las reglas de horario en una presentación.
    """
    momento = timezone.localtime()
    simulada = hora_demo()
    if simulada:
        hora, minuto = (int(x) for x in simulada.split(':'))
        momento = momento.replace(
            hour=hora, minute=minuto, second=0, microsecond=0,
        )
    return momento


def menu_del_dia(fecha: date) -> Menu | None:
    """Devuelve el menú publicado de la fecha, o None si no existe."""
    return (
        Menu.objects.filter(fecha=fecha, publicado=True)
        .prefetch_related('productos')
        .first()
    )


def pedido_activo(usuario, fecha: date) -> Pedido | None:
    """Consulta exclusivamente el pedido activo del trabajador indicado."""
    return (
        Pedido.objects.filter(
            trabajador=usuario, fecha_servicio=fecha, estado='activo',
        )
        .prefetch_related('detalles__producto')
        .first()
    )


def puede_cancelar(pedido: Pedido, momento: datetime | None = None) -> bool:
    """Indica si el estado y la fecha permiten cancelar antes del límite."""
    momento = momento or ahora()
    return (
        pedido.estado == 'activo'
        and pedido.fecha_servicio >= momento.date()
        and not (pedido.fecha_servicio == momento.date()
                 and momento.time() >= HORA_LIMITE_CANCELACION)
    )


def crear_pedido(usuario, producto_id: int | str | None) -> Pedido:
    """Crea el pedido, su detalle y la auditoría en una transacción.

    Args:
        usuario: Trabajador autenticado que solicita su almuerzo.
        producto_id: Identificador de un producto activo del menú de hoy.

    Returns:
        Pedido activo almacenado junto con su detalle e historial.

    Raises:
        ReglaNegocioError: Si incumple las reglas o falla la integridad.

    Efectos secundarios:
        Almacena pedido, detalle e historial; los revierte si alguno falla.
    """
    momento = ahora()
    hoy = momento.date()

    if momento.time() >= HORA_LIMITE_PEDIDO:
        raise ReglaNegocioError(
            'Los pedidos se reciben solo antes de las 11:00.',
        )

    try:
        producto_id = int(producto_id)
    except (TypeError, ValueError) as error:
        raise ReglaNegocioError('Debes elegir un almuerzo válido.') from error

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

            pedido = Pedido.objects.create(
                trabajador=usuario, fecha_servicio=hoy,
            )
            DetallePedido.objects.create(
                pedido=pedido, producto=producto, cantidad=1,
            )
            Historial.objects.create(
                usuario=usuario, pedido=pedido, accion='creado',
                detalle='Pedido creado con un almuerzo del menú del día.',
            )
    except IntegrityError as error:
        # El rollback ya terminó: un fallo del detalle o la auditoría no
        # significa que exista un pedido duplicado.
        raise ReglaNegocioError(
            'No se pudo guardar el pedido completo. Inténtalo nuevamente.',
        ) from error

    return pedido


def cancelar_pedido(usuario, pedido_id: int) -> Pedido:
    """Cancela un pedido propio y registra la acción de forma indivisible.

    Args:
        usuario: Trabajador autenticado propietario del pedido.
        pedido_id: Identificador del pedido que se desea cancelar.

    Returns:
        Pedido conservado en la base de datos con estado cancelado.

    Raises:
        ReglaNegocioError: Si el pedido es ajeno, el horario no permite
            cancelar, ya está cancelado o falla la integridad del registro.

    Efectos secundarios:
        Actualiza el estado y crea el historial; ambos se revierten si fallan.
    """
    momento = ahora()

    try:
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
                raise ReglaNegocioError(
                    'Los pedidos solo se pueden cancelar antes de las 10:30.',
                )

            # El estado y la auditoría se confirman juntos o se revierten.
            pedido.estado = 'cancelado'
            pedido.save(update_fields=['estado'])
            Historial.objects.create(
                usuario=usuario, pedido=pedido, accion='cancelado',
                detalle=(
                    'Pedido cancelado por su propietario antes del límite.'
                ),
            )
    except IntegrityError as error:
        raise ReglaNegocioError(
            'No se pudo registrar la cancelación. El pedido sigue activo.',
        ) from error

    return pedido
