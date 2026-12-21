# Ejecutar QuickLunch en Windows con XAMPP

## La próxima vez

1. Abre XAMPP y pulsa **Start** en **MySQL**. Apache no es necesario: Django sirve la aplicación.
2. Abre PowerShell en la carpeta del proyecto.
3. Ejecuta:

```powershell
py manage.py migrate
py manage.py runserver
```

4. Abre http://127.0.0.1:8000/.

Deja PowerShell abierto mientras uses la aplicación. Para detenerla, presiona `Ctrl+C`.

## Solo la primera vez

Instala las dependencias:

```powershell
py -m pip install -r requirements.txt
```

La base local predeterminada se llama `quicklunch` y usa `root` sin contraseña, como en una instalación local típica de XAMPP. Si todavía no existe, créala una vez desde phpMyAdmin con el nombre `quicklunch`.

Para entrar al panel de administración, crea un superusuario una vez:

```powershell
py manage.py createsuperuser
```

## Si `py` no se reconoce

Prueba los mismos comandos reemplazando `py` por `python`. Si instalaste las dependencias dentro del entorno del proyecto, usa:

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver
```

La hora de demostración viene configurada en `quicklunch/settings.py` (`10:15`). Para usar la hora real de Chile, cambia `QUICKLUNCH_HORA_DEMO` a `None`.
