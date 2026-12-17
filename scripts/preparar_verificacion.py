"""Crea una base MariaDB nueva y exclusiva para verificar la instalación."""

import os
import re

import pymysql


def main() -> None:
    """Crea la base indicada; rechaza nombres habituales y bases existentes."""
    nombre = os.environ['QUICKLUNCH_DB_NAME']
    if not re.fullmatch(r'quicklunch_verificacion_[a-z0-9_]+', nombre):
        raise SystemExit('El nombre debe comenzar con quicklunch_verificacion_.')
    with pymysql.connect(
        host=os.environ.get('QUICKLUNCH_DB_HOST', 'localhost'),
        port=int(os.environ.get('QUICKLUNCH_DB_PORT', '3306')),
        user=os.environ.get('QUICKLUNCH_DB_USER', 'root'),
        password=os.environ.get('QUICKLUNCH_DB_PASSWORD', ''),
        autocommit=True,
    ) as conexion:
        with conexion.cursor() as cursor:
            cursor.execute('SELECT VERSION()')
            version = cursor.fetchone()[0]
            if 'mariadb' not in version.lower():
                raise SystemExit('La verificación requiere MariaDB.')
            print(f'Servidor: {version}')
            # Sin IF NOT EXISTS: nunca se reutiliza una base con datos previos.
            cursor.execute(
                f'CREATE DATABASE `{nombre}` '
                'CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci'
            )
            print(f'Base nueva y vacía: {nombre}')


if __name__ == '__main__':
    main()
