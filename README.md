# QuickLunch

Módulo B de pedidos y cancelaciones: Django, MariaDB, HTML y CSS. Mantiene
la arquitectura monolítica MVT con reglas y transacciones en `pedidos/services.py`.

## Ejecutar en Windows con XAMPP

Inicia **MySQL** en XAMPP; Apache no es necesario porque Django sirve la web.
Desde PowerShell, en la carpeta del proyecto, ejecuta:

```powershell
py manage.py migrate
py manage.py runserver
```

Abre http://127.0.0.1:8000/. La configuración local predeterminada usa la base
`quicklunch` y el usuario `root` sin contraseña. Solo en la primera ejecución,
instala las dependencias con `py -m pip install -r requirements.txt` y crea un
superusuario con `py manage.py createsuperuser`. Consulta también la
[guía de ejecución](docs/GUIA_EJECUCION.md).
## Reglas y hora de demostración

Cada trabajador puede tener un pedido activo por fecha. Solo admite productos
activos del menú publicado del día. Puede crear hasta las 10:59:59 y cancelar
hasta las 10:29:59: exactamente a las 11:00:00 y 10:30:00 se rechaza la acción.
Solo consulta y cancela sus propios pedidos. Cancelar conserva el pedido y
registra la acción; el cambio y la auditoría se confirman en una transacción.

En `quicklunch/settings.py`, `QUICKLUNCH_HORA_DEMO = '10:15'` usa la fecha local
de hoy con esa hora para validar reglas de negocio. Ejemplos: `'10:45'` permite
pedir pero no cancelar; `'11:05'` rechaza ambas acciones. Configurar
`QUICKLUNCH_HORA_DEMO = None` para usar la hora real de `America/Santiago`.
Las marcas `auto_now_add` de Django (`creado_en`, `fecha_hora`) siempre registran
la hora real, aunque las reglas usen la simulada. Las pruebas fijan su propio reloj.

## Pruebas y consistencia del esquema

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test pedidos --noinput
```

Las pruebas usan el servidor MariaDB configurado, crean una base `test_` seguida
del nombre configurado, aplican las migraciones y la eliminan al terminar.
Usar un servidor de desarrollo y una cuenta autorizada para crear esa base.
No usar `--keepdb` para comprobar una instalación limpia. No se deshabilitan
migraciones ni se sustituye el motor por SQLite.

La advertencia `models.W036` es esperada: MariaDB no crea la unicidad condicional
de Pedido. El bloqueo de la fila del trabajador (`select_for_update`) y la
comprobación de duplicados en la transacción protegen las creaciones realizadas
por los servicios. No se debe crear pedidos directamente saltándose el servicio.

No se agrega migración correctiva: los modelos recuperan exactamente el estado
final de `0003`; `makemigrations --check --dry-run` devuelve `No changes detected`.
Se mantienen intactas las migraciones históricas.

## Verificación automática de una instalación limpia

El script crea una base con nombre aleatorio `quicklunch_verificacion_<id>`;
rechaza reutilizar una base existente y conserva el resultado para inspección.
Nunca borra, reinicia ni migra la base habitual. La cuenta debe poder crear y
administrar las bases de verificación y sus bases de prueba. Un administrador
puede otorgar estos permisos solo en un servidor de desarrollo:

```sql
GRANT ALL PRIVILEGES ON `quicklunch\_verificacion\_%`.* TO 'quicklunch'@'localhost';
GRANT ALL PRIVILEGES ON `test\_quicklunch\_verificacion\_%`.* TO 'quicklunch'@'localhost';
```

Con las variables de conexión anteriores (no necesita modificar el nombre de
la base habitual), ejecutar:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/verificar.ps1 -Python .\.venv\Scripts\python.exe
```

La opción de ejecución afecta únicamente a ese proceso. Ejecuta en orden:
`check`, `makemigrations --check --dry-run`, `migrate`, `menu_demo` y `test pedidos`.
Se detiene ante el primer error y restaura la variable del nombre de la base.
Finalmente captura `SHOW CREATE TABLE` y un pedido ficticio antes y después de
cancelarlo, con su auditoría. El registro queda en `docs/evidencias/`.
No imprime las credenciales. Cada ejecución conserva una base nueva; su limpieza
posterior corresponde al administrador tras revisar las evidencias.


