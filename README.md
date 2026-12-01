# QuickLunch · Módulo A de Menús

Proyecto académico de Ingeniería de Software. Usa Django con arquitectura MVT, vistas basadas en funciones, formularios y plantillas HTML.

## Ejecutar en local

El proyecto utiliza la base **QuickLunch** que ya está configurada en `quicklunch/settings.py`. Inicia MySQL o MariaDB antes de ejecutar los comandos. Se verificó con Python 3.14, Django 6.1.2, PyMySQL y MariaDB 10.11.19. Si faltan los paquetes de Python, instala Django y PyMySQL con `python -m pip install Django==6.1.2 PyMySQL`. En Windows también puedes usar `py` si ese es el comando de tu instalación de Python.

```powershell
python manage.py migrate
python manage.py test pedidos
python manage.py runserver
```

Abre `http://127.0.0.1:8000/` para ingresar a QuickLunch. Si aún no existe un superusuario, créalo con `python manage.py createsuperuser` y entra a `/admin/` para administrar las cuentas y los grupos.

## Cuentas y permisos

- **Trabajador.** Crea un usuario activo en Django Admin. Puede iniciar sesión, consultar el catálogo de productos activos por categoría y abrir menús publicados.
- **Administrador de menús.** En Django Admin crea un grupo con los permisos de la tabla y agrega a sus integrantes. También puedes probar la gestión con el superusuario.

| Modelo | Permisos del grupo de administradores |
| --- | --- |
| Producto | `view_producto`, `add_producto`, `change_producto` |
| Menú | `view_menu`, `add_menu`, `change_menu` |
| Historial | `view_historial` |

## Flujo para la demostración

1. En **Gestión → Productos**, agrega y edita productos. El nombre y la categoría identifican al producto. Se validan los campos requeridos y los precios desde Django.
2. Para mostrar una foto propia, guarda el archivo en `static/images` y escribe su ruta relativa, por ejemplo `images/ensalada.jpg`, en el campo **Imagen**. Las tarjetas con el campo vacío usan `static/images/sin-foto.jpg`.
3. En **Gestión → Menús**, crea un borrador con una fecha y al menos un producto activo. Cada fecha admite un menú. Puedes editar las asociaciones del borrador antes de publicarlo.
4. Publica el menú. En **Menús publicados** se abre el menú de hoy si existe y se puede navegar a las demás fechas publicadas. Al deshabilitar un producto, se oculta del catálogo y de la vista pública del menú, aunque su asociación sigue guardada.
5. En **Gestión → Historial**, consulta quién creó o editó un borrador, publicó un menú o deshabilitó un producto. Cada registro guarda el usuario, la acción, la fecha y un detalle.

## Archivos del módulo

| Archivo | Para qué sirve |
| --- | --- |
| `pedidos/models.py` | Reutiliza Producto, Menu, MenuProducto e Historial. Define las restricciones para el precio y los nombres duplicados dentro de una categoría. |
| `pedidos/forms.py` | Valida productos y reúne la fecha y los productos activos para crear o editar un borrador. |
| `pedidos/views.py` | Controla sesiones, permisos, consultas, formularios y cambios que se registran en el historial. |
| `quicklunch/urls.py` | Conecta las vistas con las rutas de QuickLunch y habilita Django Admin. |
| `quicklunch/settings.py` | Configura la ruta de inicio de sesión, el idioma y la zona horaria de Chile. |
| `pedidos/migrations/0003_modulo_menus.py` | Permite registrar acciones en el historial sin vincularlas a pedidos y agrega las restricciones de productos. |
| `pedidos/tests.py` | Comprueba el flujo válido, los datos inválidos y las restricciones de acceso y disponibilidad. |
| `templates/base.html` | Muestra la cabecera, el cierre de sesión, las categorías y los enlaces de gestión autorizados. |
| `templates/inicio.html`, `fondos.html`, `postres.html` y `bebidas.html` | Muestran cada categoría usando la plantilla común `tarjetas.html`, que incluye imagen, descripción y precio. |
| `templates/login.html` y `formulario.html` | Muestran el formulario de inicio de sesión y el formulario compartido de productos y menús. |
| `templates/menus.html`, `gestionar_menus.html`, `productos.html` e `historial.html` | Muestran los menús publicados y los listados de gestión. |
| `static/css/style.css` | Define la cabecera roja, la barra lateral, las tarjetas y la adaptación a pantallas angostas. |
| `static/images/sin-foto.jpg` | Foto de respaldo para los productos que todavía no tienen imagen. |
| `README.md` | Documenta la puesta en marcha, la demostración y los conceptos de Django usados. |

`pedidos/admin.py` conserva el archivo base. Django Admin ya incorpora la gestión de usuarios y grupos. La gestión de productos y menús se hace en QuickLunch.

## Herramientas de Django fuera del listado de clases

No se adjuntaron los PPT. Esta lista compara el código con los contenidos enumerados en el encargo.

- **Autenticación, permisos y POST.** `AuthenticationForm`, `login()`, `logout()`, los grupos, `has_perm()` y los decoradores oficiales `login_required`, `permission_required` y `require_POST` permiten validar la sesión, los permisos y el método desde el servidor. [Autenticación de Django](https://docs.djangoproject.com/en/6.1/topics/auth/default/) · [Decoradores HTTP](https://docs.djangoproject.com/en/6.1/topics/http/decorators/)
- **Relaciones y selección múltiple.** Se reutiliza `ManyToManyField` con `MenuProducto`. `ModelMultipleChoiceField` muestra las casillas y valida que cada ID corresponda a un producto activo. [Campos de formulario](https://docs.djangoproject.com/en/6.1/ref/forms/fields/#modelmultiplechoicefield)
- **Integridad.** `MinValueValidator` valida el precio en Django. `CheckConstraint` y `UniqueConstraint` protegen los datos en la base. `transaction.atomic()` agrupa los cambios que se deben guardar juntos, como publicar un menú y registrarlo en el historial. `select_for_update()` bloquea temporalmente las filas relevantes durante esas operaciones. Se captura `IntegrityError` para mostrar un error de formulario si una restricción impide el guardado. [Restricciones](https://docs.djangoproject.com/en/6.1/ref/models/constraints/) · [Transacciones](https://docs.djangoproject.com/en/6.1/topics/db/transactions/) · [Bloqueo de filas](https://docs.djangoproject.com/en/6.1/ref/models/querysets/#select-for-update)
- **Consultas y respuestas.** `get_object_or_404()` devuelve 404 si una URL apunta a un registro inexistente o a un menú borrador en la consulta pública. `order_by()`, `first()`, `exclude()` y `select_related()` permiten ordenar, escoger un resultado, excluir el producto en edición y traer el usuario del historial en la misma consulta. Se comparan nombres con `__iexact` y se usa `save(update_fields=…)` para guardar solo los campos de la operación.
- **Interfaz.** Se usan los mensajes de Django para informar el resultado de los cambios, `timezone.localdate()` para la fecha local y las utilidades de plantillas `include`, `with`, `url`, `date` y `floatformat` para reutilizar HTML y mostrar fechas y precios. La plantilla de gestión consulta `perms` para mostrar los enlaces autorizados.
- **Pruebas.** `TestCase` y el cliente de Django permiten simular peticiones GET y POST con distintos usuarios en una base temporal. [Herramientas de pruebas](https://docs.djangoproject.com/en/6.1/topics/testing/tools/)

## Foto de respaldo

La imagen `static/images/sin-foto.jpg` se generó con ImageGen integrado y se exportó a JPEG.

> Create a single landscape 3:2 photograph for the generic fallback image of a Spanish-language academic lunch-menu website called QuickLunch. Minimal editorial restaurant photograph from overhead: a clean empty matte off-white ceramic plate centered on a light cool-gray tabletop, with a neatly folded deep-red napkin and simple silver cutlery just off to one side. Bright soft natural lighting and subtle shadows, balanced composition with room around the objects so a wide card crop works. This is a neutral placeholder for any food or drink, so show no food, no beverages, no text, no people, no logos, no watermark. Photo-real, modern, restrained.
