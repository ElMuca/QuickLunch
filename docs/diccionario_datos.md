# Diccionario de datos

Corresponde a los modelos y a `SHOW CREATE TABLE` después de aplicar 0001–0003
sobre MariaDB 10.11.19. El SQL real se conserva en el registro de verificación.
Todas las tablas usan InnoDB, `utf8mb4_unicode_ci` y clave primaria `id bigint`
autoincremental. Las claves a `auth_user.id` son `int`. Solo `Historial.pedido_id`
admite NULL. `blank=True` permite una cadena vacía, no implica NULL SQL.
Los valores predeterminados indicados son del ORM, no DEFAULT del servidor.

| Tabla | Columnas además de id (tipo SQL) | Reglas del modelo |
| --- | --- | --- |
| pedidos_producto | nombre varchar(100), descripcion varchar(200), precio decimal(8,2), activo tinyint(1), categoria varchar(20), imagen varchar(200) | descripcion e imagen admiten texto vacío; activo=True; categoria=inicio; precio >= 0 |
| pedidos_menu | fecha date, publicado tinyint(1) | fecha única; publicado=False |
| pedidos_menuproducto | menu_id bigint, producto_id bigint | Par menu/producto único |
| pedidos_pedido | trabajador_id int, fecha_servicio date, creado_en datetime(6), estado varchar(10) | estado=activo; creado_en usa hora real al crear |
| pedidos_detallepedido | pedido_id bigint, producto_id bigint, cantidad int unsigned | cantidad=1, SQL exige cantidad >= 0 |
| pedidos_historial | usuario_id int, pedido_id bigint NULL, accion varchar(30), fecha_hora datetime(6), detalle varchar(150) | pedido opcional; detalle admite texto vacío; fecha_hora usa hora real al crear |

Categorías: `inicio` (Plato de entrada), `fondos` (Plato de fondo), `postres`
(Postre), `bebidas` (Bebida). Estados: `activo`, `cancelado`. Estos valores se
validan por Django mediante choices; no son ENUM ni CHECK en SQL.

| Restricción | Aplicación real |
| --- | --- |
| producto_nombre_categoria_unico | UNIQUE(nombre, categoria) en MariaDB |
| producto_precio_no_negativo | CHECK(precio >= 0) en MariaDB y MinValueValidator(0) en Django |
| menu_producto_unico | UNIQUE(menu_id, producto_id) en MariaDB |
| fecha de Menu | UNIQUE(fecha) en MariaDB |
| pedido_activo_unico_por_dia | Declarada en Django; MariaDB no la crea. El servicio bloquea al trabajador y comprueba fecha/estado |

| Relación | on_delete de Django |
| --- | --- |
| MenuProducto.menu → Menu | CASCADE |
| MenuProducto.producto → Producto | PROTECT |
| Pedido.trabajador → usuario | PROTECT |
| DetallePedido.pedido → Pedido | CASCADE |
| DetallePedido.producto → Producto | PROTECT |
| Historial.usuario → usuario | PROTECT |
| Historial.pedido → Pedido | PROTECT; permite NULL para otras acciones |

Django ejecuta CASCADE y PROTECT mediante su ORM; el SQL observado declara las
claves foráneas sin `ON DELETE CASCADE`. No confundir la política del ORM con
una cascada del servidor. `Menu.productos` no es una columna: utiliza la tabla
intermedia `pedidos_menuproducto`. Cancelar nunca elimina filas.
