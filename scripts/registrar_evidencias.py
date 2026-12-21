"""Registra el esquema real y un pedido ficticio antes y después de cancelar.

Se ejecuta mediante manage.py shell solamente sobre la base de verificación.
"""

import json
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import connection

from pedidos.models import Historial, Menu, Pedido
from pedidos.services import ahora, cancelar_pedido, crear_pedido


if not connection.settings_dict['NAME'].startswith('quicklunch_verificacion_'):
    raise RuntimeError('Las evidencias solo se generan en la base aislada.')

with connection.cursor() as cursor:
    for tabla in sorted(connection.introspection.table_names()):
        if tabla.startswith('pedidos_'):
            cursor.execute(f'SHOW CREATE TABLE `{tabla}`')
            print(cursor.fetchone()[1])

usuario = get_user_model().objects.create_user('evidencia_ficticia')
menu = Menu.objects.get(fecha=ahora().date(), publicado=True)
producto = menu.productos.filter(activo=True).first()
momento = ahora().replace(hour=9, minute=0, second=0, microsecond=0)
with patch('pedidos.services.ahora', return_value=momento):
    pedido = crear_pedido(usuario, producto.pk)
    print('ANTES:', json.dumps(Pedido.objects.values().get(pk=pedido.pk), default=str))
    cancelar_pedido(usuario, pedido.pk)
    print('DESPUÉS:', json.dumps(Pedido.objects.values().get(pk=pedido.pk), default=str))
    print('AUDITORÍA:', json.dumps(
        list(Historial.objects.filter(pedido=pedido).order_by('id').values()),
        default=str, ensure_ascii=False,
    ))
