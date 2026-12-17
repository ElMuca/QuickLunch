# QuickLunch

Módulo B de pedidos y cancelaciones: Django, MariaDB, HTML y CSS. Mantiene
la arquitectura monolítica MVT con reglas y transacciones en `pedidos/services.py`.

## Requisitos e instalación en Windows

Entorno verificado: Python 3.13.3, Django 6.1.2, PyMySQL 1.2.4 y MariaDB
10.11.19 con tablas InnoDB. Instalar Python y MariaDB antes de continuar.
XAMPP debe incluir una versión compatible de MariaDB; no todas sus versiones
incluyen el mismo servidor. Las dependencias se declaran en `requirements.txt`.

Desde PowerShell en la carpeta del proyecto:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Se usa el ejecutable del entorno explícitamente; no es necesario activar scripts.
Los comandos siguientes usan `python`: si no activaste el entorno, reemplázalo
por `.\.venv\Scripts\python.exe`.

Iniciar MariaDB desde XAMPP o su servicio. Conectarse usando un administrador
(`mariadb -u root -p`, o `C:\xampp\mysql\bin\mariadb.exe -u root -p`) y ejecutar:

```sql
CREATE DATABASE QuickLunch CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'quicklunch'@'localhost' IDENTIFIED BY '<contraseña-local-elegida>';
GRANT ALL PRIVILEGES ON QuickLunch.* TO 'quicklunch'@'localhost';
```

El marcador de contraseña debe sustituirse localmente. No guardar credenciales
en el repositorio. Configurar la misma conexión en la sesión PowerShell:

```powershell
$env:QUICKLUNCH_DB_NAME = 'QuickLunch'
$env:QUICKLUNCH_DB_USER = 'quicklunch'
$credencial = Get-Credential -UserName quicklunch -Message 'Clave local de MariaDB'
$env:QUICKLUNCH_DB_PASSWORD = $credencial.GetNetworkCredential().Password
$env:QUICKLUNCH_DB_HOST = 'localhost'
$env:QUICKLUNCH_DB_PORT = '3306'
python manage.py migrate
python manage.py createsuperuser
python manage.py menu_demo
python manage.py runserver
```

Abrir http://127.0.0.1:8000/. Desde `/admin/`, crear usuarios ficticios en
Usuarios (por ejemplo `trabajador_demo` y `otro_demo`), establecer contraseñas
de prueba y dejarlos activos, sin permisos de personal. Inician sesión en
`/login/`. No usar datos personales reales. `QUICKLUNCH_SECRET_KEY` permite
establecer una clave privada por entorno; el valor predeterminado sirve para
el desarrollo local.

`menu_demo` crea tres platos de fondo y publica el menú de hoy. Puede repetirse
sin duplicar productos de esa categoría ni asociaciones; también completa un
menú vacío existente. Omite los productos deshabilitados y rechaza publicar
si no queda ninguno activo. Un fallo revierte todos los cambios de la ejecución.
Un producto con el mismo nombre en otra categoría es un producto diferente.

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

## Documentación

- [Informe técnico y flujo de cancelación](docs/informe_tecnico.md).
- [Diccionario de datos](docs/diccionario_datos.md).
- [Resultados reales antes y después](docs/resultados.md).
- [Declaración del uso de IA y pendientes de autoría](docs/uso_ia.md).

No se encontró el documento original de buenas prácticas del profesor; se
aplicaron los criterios PEP 8 y PEP 257 enumerados en la solicitud. No se
proporcionó una bitácora de contribuciones individuales; debe completarla el
equipo con sus datos reales.
