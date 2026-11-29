"""Importa enlaces públicos desde enlaces.ini antes de generar el sitio."""

from configparser import ConfigParser, Error

from .backups import backup_database
from .data import ContentError, https_url, local_asset
from .database import get_connection, load_from_connection


NETWORKS = {'youtube': 'YouTube', 'facebook': 'Facebook', 'tiktok': 'TikTok',
            'instagram': 'Instagram', 'x': 'X'}
FIELDS = {'nombre': 'nombre', 'descripcion': 'descripcion', 'region': 'region',
          'ciudad': 'ciudad', 'direccion': 'direccion', 'pastor': 'pastor_texto',
          'foto': 'foto', 'ejemplo': 'ejemplo'}

PASTOR_TABLE = '''CREATE TABLE IF NOT EXISTS pastor_principal (
    clave TEXT PRIMARY KEY, valor TEXT NOT NULL
)'''


def pastor_values(conn):
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='pastor_principal'").fetchone():
        return {}
    return dict(conn.execute('SELECT clave, valor FROM pastor_principal').fetchall())


def photo_path(value):
    if value and '/' not in value and '\\' not in value:
        return 'assets/images/fotos/' + value
    return value


def load_principal_pastor(root):
    with get_connection(root) as conn:
        values = pastor_values(conn)
    if not values.get('nombre'):
        return None
    foto = values.get('foto', '')
    if foto:
        local_asset(foto, root, 'pastor_principal.foto')
    redes = []
    for key, label in NETWORKS.items():
        if values.get(key):
            https_url(values[key], f'pastor_principal.{key}')
            redes.append({'nombre': label, 'url': values[key]})
    return {'nombre': values['nombre'], 'descripcion': values.get('descripcion', ''), 'foto': foto,
            'redes': redes, 'correo': '', 'telefono': '', 'whatsapp': ''}


def principal_pastor_changes(conn, section, changes, root):
    old = pastor_values(conn)
    values = dict(old)
    for key, raw in section.items():
        if key not in {'nombre', 'descripcion', 'foto', *NETWORKS}:
            raise ContentError(f'enlaces.ini [pastor_principal]: campo desconocido {key}.')
        value = raw.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
            value = value[1:-1].strip()
        if key in NETWORKS and value:
            https_url(value, f'enlaces.ini [pastor_principal] {key}')
        if key == 'foto' and value:
            value = photo_path(value)
            local_asset(value, root, 'pastor_principal.foto')
        values[key] = value
    if not values.get('nombre'):
        raise ContentError('enlaces.ini [pastor_principal]: complete nombre.')
    if old != values:
        changes.append((PASTOR_TABLE, ()))
        for key, value in values.items():
            changes.append(('INSERT INTO pastor_principal (clave, valor) VALUES (?, ?) ON CONFLICT(clave) DO UPDATE SET valor=excluded.valor', (key, value)))


def content_changes(conn, owner, key, value, changes):
    """Devuelve True cuando la clave es un dato editorial conocido."""
    if owner is None:
        if key not in {'nombre', 'nombre_corto'}:
            return False
        old = conn.execute(f'SELECT {key} FROM iglesia WHERE id = 1').fetchone()[0]
        if old != value:
            changes.append((f'UPDATE iglesia SET {key} = ? WHERE id = 1', (value,)))
    elif key in FIELDS:
        column = FIELDS[key]
        if key == 'ejemplo':
            if value not in {'0', '1'}:
                raise ContentError('enlaces.ini: ejemplo debe ser 0 o 1.')
            value = int(value)
        if key == 'pastor' and conn.execute('SELECT 1 FROM pastores_congregaciones WHERE congregacion_id = ?', (owner,)).fetchone():
            raise ContentError('Esta congregación tiene pastores vinculados; edítelos con scripts/admin.py.')
        old = conn.execute(f'SELECT {column} FROM congregaciones WHERE id = ?', (owner,)).fetchone()[0]
        if old != value:
            changes.append((f'UPDATE congregaciones SET {column} = ? WHERE id = ?', (value, owner)))
    elif key == 'pais':
        row = conn.execute('SELECT p.id, p.nombre, p.ejemplo FROM paises p JOIN congregaciones c ON c.pais_id = p.id WHERE c.id = ?', (owner,)).fetchone()
        if row['nombre'] != value or row['ejemplo']:
            changes.append(('UPDATE paises SET nombre = ?, ejemplo = 0 WHERE id = ?', (value, row['id'])))
    elif key == 'horarios':
        wanted = []
        for item in value.split(';') if value else []:
            parts = [part.strip() for part in item.split('|')]
            if len(parts) != 3 or not all(parts):
                raise ContentError('enlaces.ini: use horarios = Martes | 19:30 | Culto; Domingo | 11:00 | Culto')
            wanted.append(tuple(parts))
        old = [tuple(row) for row in conn.execute('SELECT dia, hora, nombre FROM horarios WHERE congregacion_id = ? ORDER BY orden, id', (owner,))]
        inactive = conn.execute('SELECT 1 FROM horarios WHERE congregacion_id = ? AND activo = 0', (owner,)).fetchone()
        if old != wanted or inactive:
            changes.append(('DELETE FROM horarios WHERE congregacion_id = ?', (owner,)))
            for order, (day, hour, name) in enumerate(wanted):
                changes.append(('INSERT INTO horarios (congregacion_id, dia, hora, nombre, orden) VALUES (?, ?, ?, ?, ?)', (owner, day, hour, name, order)))
    else:
        return False
    return True


def sync_links(root):
    path = root / 'enlaces.ini'
    if not path.exists():
        return False
    config = ConfigParser(interpolation=None, inline_comment_prefixes=None)
    try:
        config.read_string(path.read_text(encoding='utf-8-sig'))
    except (Error, UnicodeError) as exc:
        raise ContentError(f'enlaces.ini: {exc}') from exc
    if config.defaults():
        raise ContentError('enlaces.ini: no se permite una sección DEFAULT.')
    with get_connection(root, readonly=False) as conn:
        conn.execute('BEGIN IMMEDIATE')
        try:
            churches = {r[0] for r in conn.execute('SELECT id FROM congregaciones')}
            changes = []
            for section in config.sections():
                if section == 'pastor_principal':
                    principal_pastor_changes(conn, config[section], changes, root)
                    continue
                owner = None if section == 'ministerio' else section
                if owner is not None and owner not in churches:
                    valid = ', '.join(f'[{item}]' for item in sorted(churches))
                    raise ContentError(
                        f'enlaces.ini: congregación desconocida [{section}]. '
                        f'Use uno de los identificadores existentes: {valid}. '
                        'El nombre visible no cambia al editar el encabezado; '
                        'puede escribirlo en un comentario que empiece con #.')
                for key, raw in config.items(section):
                    value = raw.strip()
                    if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
                        value = value[1:-1].strip()
                    if key == 'foto':
                        value = photo_path(value)
                    if content_changes(conn, owner, key, value, changes):
                        continue
                    if key not in NETWORKS and not (key == 'mapa' and owner is not None):
                        raise ContentError(f'enlaces.ini [{section}]: campo desconocido {key}.')
                    if value:
                        https_url(value, f'enlaces.ini [{section}] {key}')
                    if key == 'mapa':
                        old = conn.execute('SELECT mapa FROM congregaciones WHERE id = ?', (owner,)).fetchone()[0]
                        if old != value:
                            changes.append(('UPDATE congregaciones SET mapa = ? WHERE id = ?', (value, owner)))
                    else:
                        name = NETWORKS[key]
                        rows = conn.execute('SELECT id, url FROM redes_sociales WHERE congregacion_id IS ? AND lower(nombre) = lower(?)', (owner, name)).fetchall()
                        if len(rows) > 1:
                            raise ContentError(f'enlaces.ini [{section}]: hay varias redes llamadas {name}; corrija los duplicados en la base.')
                        if rows and not value:
                            changes.append(('DELETE FROM redes_sociales WHERE id = ?', (rows[0]['id'],)))
                        elif rows and rows[0]['url'] != value:
                            changes.append(('UPDATE redes_sociales SET url = ? WHERE id = ?', (value, rows[0]['id'])))
                        elif not rows and value:
                            changes.append(('INSERT INTO redes_sociales (congregacion_id, nombre, url) VALUES (?, ?, ?)', (owner, name, value)))
            if not changes:
                conn.rollback()
                return False
            backup = backup_database(root)
            for sql, params in changes:
                conn.execute(sql, params)
            load_from_connection(conn, root, public_only=False)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    print(f'Información y enlaces guardados en SQLite. Respaldo anterior: {backup}')
    return True
