"""Edición local parametrizada, con respaldo y validación antes del commit."""

from .backups import backup_database
from .data import ContentError
from .database import EDITABLE_TABLES, get_connection, load_from_connection, rows


def table_info(conn, table):
    if table not in EDITABLE_TABLES:
        raise ContentError('Tabla no editable. Opciones: ' + ', '.join(EDITABLE_TABLES))
    return [dict(row) for row in conn.execute(f'PRAGMA table_info("{table}")')]


def modify(root, table, values, keys=None):
    if not values:
        raise ContentError('Indique al menos un --campo NOMBRE VALOR.')
    with get_connection(root) as conn:
        info = table_info(conn, table)
    allowed = {row['name'] for row in info}
    if not values.keys() <= allowed or (keys is not None and not keys.keys() <= allowed):
        raise ContentError('Hay columnas desconocidas; consulte admin.py estructura TABLA.')
    primary = {row['name'] for row in info if row['pk']}
    if keys is not None and keys.keys() != primary:
        raise ContentError('Use --clave para toda la clave primaria: ' + ', '.join(sorted(primary)))
    backup = backup_database(root)
    with get_connection(root, readonly=False) as conn:
        try:
            conn.execute('BEGIN IMMEDIATE')
            if keys is None:
                columns = ', '.join(f'"{column}"' for column in values)
                placeholders = ', '.join('?' for _ in values)
                cursor = conn.execute(f'INSERT INTO "{table}" ({columns}) VALUES ({placeholders})', tuple(values.values()))
            else:
                assignments = ', '.join(f'"{column}" = ?' for column in values)
                where = ' AND '.join(f'"{column}" = ?' for column in keys)
                cursor = conn.execute(f'UPDATE "{table}" SET {assignments} WHERE {where}', tuple(values.values()) + tuple(keys.values()))
                if cursor.rowcount != 1:
                    raise ContentError('No se encontró exactamente un registro con esa clave. No se guardó el cambio.')
            load_from_connection(conn, root, public_only=False)
            conn.commit()
            return {'filas_modificadas': cursor.rowcount, 'respaldo': str(backup)}
        except Exception:
            conn.rollback()
            raise


def list_records(root, table):
    with get_connection(root) as conn:
        table_info(conn, table)
        return rows(conn, table)
