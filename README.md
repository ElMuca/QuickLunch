# QuickLunch – cómo probarlo

1. Instalar dependencias (con XAMPP/MariaDB encendido y la BD `QuickLunch` creada):
   pip install django pymysql
2. Crear tablas:            python manage.py migrate
3. Crear usuario admin:     python manage.py createsuperuser
4. Cargar menú de ejemplo:  python manage.py menu_demo
5. Ejecutar:                python manage.py runserver

- Trabajadores: créalos en /admin (Usuarios) e inician sesión en /login.
- Menú del día: en /admin > Menus, crea el menú de la fecha, márcalo "publicado" y agrega productos.
- Pruebas automatizadas:    python manage.py test pedidos

Reglas: 1 pedido activo por trabajador al día, pedidos antes de las 11:00,
cancelación antes de las 10:30 (el pedido cancelado queda en el historial).

## Presentación fuera del horario (modo demo)

En quicklunch/settings.py cambia QUICKLUNCH_HORA_DEMO (runserver se recarga solo):
- '10:15' → se puede pedir y cancelar
- '10:45' → se puede pedir, pero ya no cancelar
- '11:05' → ya no se puede pedir
Déjalo en None para usar la hora real. Las pruebas automatizadas no se ven afectadas.
