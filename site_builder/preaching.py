"""Catálogo público editable en INI; enlaces de video sin API ni reproductor."""
import re
from datetime import datetime
from configparser import ConfigParser, Error
from urllib.parse import parse_qs, urlsplit

from .backups import backup_database
from .data import ContentError, local_asset, validate_string
from .database import get_connection, load_from_connection

LOGO = 'assets/images/identidad/logo-transparente.png'
FIELDS = {'titulo', 'youtube', 'predicador', 'texto_biblico', 'descripcion', 'fecha',
          'congregacion', 'publicado', 'imagen'}


def video_id(url):
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return None
    if parts.scheme != 'https' or parts.username or parts.password or port:
        return None
    segments = parts.path.strip('/').split('/')
    if parts.hostname == 'youtu.be' and len(segments) == 1:
        value = segments[0]
    elif parts.hostname in {'youtube.com', 'www.youtube.com', 'm.youtube.com'}:
        if parts.path == '/watch':
            value = parse_qs(parts.query).get('v', [''])[0]
        elif len(segments) == 2 and segments[0] in {'shorts', 'live', 'embed'}:
            value = segments[1]
        else:
            return None
    else:
        return None
    return value if re.fullmatch(r'[A-Za-z0-9_-]{11}', value) else None


def sync_preaching(root):
    """Valida todo el archivo y guarda cambios juntos; omitir una ficha no la borra."""
    path = root / 'predicaciones.ini'
    if not path.exists():
        return {}
    config = ConfigParser(interpolation=None, inline_comment_prefixes=None)
    try:
        # Cada campo ocupa una línea. La sangría accidental no debe convertir
        # una sección entera en la continuación del valor anterior.
        config.read_string('\n'.join(line.lstrip() for line in path.read_text(encoding='utf-8-sig').splitlines()))
    except (Error, UnicodeError) as exc:
        raise ContentError(f'predicaciones.ini: {exc}') from exc
    if config.defaults():
        raise ContentError('predicaciones.ini: no use DEFAULT.')
    defaults = dict(config['ajustes']) if config.has_section('ajustes') else {}
    if defaults.keys() - {'congregacion'}:
        raise ContentError('predicaciones.ini [ajustes]: solo se admite congregacion.')
    images = {}
    with get_connection(root, readonly=False) as conn:
        conn.execute('BEGIN IMMEDIATE')
        try:
            churches = [dict(r) for r in conn.execute('SELECT id, nombre FROM congregaciones')]

            def resolve_church(value, section):
                value = value.strip()
                if any(r['id'] == value for r in churches):
                    return value
                matches = [r['id'] for r in churches if r['nombre'].strip().casefold() == value.casefold()]
                if len(matches) == 1:
                    return matches[0]
                available = '; '.join(f"{r['nombre']} ({r['id']})" for r in churches)
                raise ContentError(f'predicaciones.ini [{section}]: congregacion desconocida o ambigua. Use su ID o nombre exacto: {available}.')

            if defaults.get('congregacion'):
                defaults['congregacion'] = resolve_church(defaults['congregacion'], 'ajustes')
            changes = []
            for key in config.sections():
                if key == 'ajustes':
                    continue
                validate_string('id', key, 'predicaciones.ini: identificador', root)
                values = {}
                for field, raw in config[key].items():
                    value = raw.strip()
                    if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
                        value = value[1:-1]
                    values[field] = value
                if values.keys() - FIELDS:
                    raise ContentError(f'predicaciones.ini [{key}]: campos desconocidos: {", ".join(sorted(values.keys() - FIELDS))}')
                if values.get('imagen'):
                    image = values['imagen']
                    if '/' not in image and '\\' not in image:
                        image = 'assets/images/fotos/' + image
                    local_asset(image, root, f'predicaciones.ini [{key}] imagen')
                    images[key] = image
                old = conn.execute('SELECT * FROM predicaciones WHERE id = ?', (key,)).fetchone()
                row = dict(old) if old else dict(id=key, titulo='', youtube='', predicador='No indicado',
                    texto_biblico='No indicado', descripcion='Predicación en video.', fecha='',
                    congregacion_id=defaults.get('congregacion', ''), categoria='Predicaciones',
                    publicado=1, ejemplo=0, audio='', pastor_id=None, orden=0)
                for field, value in values.items():
                    if field == 'imagen':
                        continue
                    if field == 'publicado':
                        if value not in {'0', '1'}:
                            raise ContentError(f'predicaciones.ini [{key}]: publicado debe ser 0 o 1.')
                        value = int(value)
                    if not value and field in {'predicador', 'texto_biblico', 'descripcion'}:
                        value = 'Predicación en video.' if field == 'descripcion' else 'No indicado'
                    if field == 'fecha' and re.fullmatch(r'\d{2}-\d{2}-\d{4}', value):
                        try:
                            value = datetime.strptime(value, '%d-%m-%Y').date().isoformat()
                        except ValueError as exc:
                            raise ContentError(f'predicaciones.ini [{key}]: fecha inválida; use DD-MM-AAAA o AAAA-MM-DD.') from exc
                    row['congregacion_id' if field == 'congregacion' else field] = value
                row['ejemplo'] = 0
                if not row['titulo'].strip() or not video_id(row['youtube']):
                    raise ContentError(f'predicaciones.ini [{key}]: complete titulo y un enlace HTTPS a un video de YouTube, no a un canal o lista.')
                row['congregacion_id'] = resolve_church(row['congregacion_id'], key)
                if not old or dict(old) != row:
                    changes.append((old is not None, row))
            if changes:
                backup = backup_database(root)
                for exists, row in changes:
                    if exists:
                        fields = [k for k in row if k != 'id']
                        conn.execute('UPDATE predicaciones SET ' + ', '.join(f'{k}=?' for k in fields) + ' WHERE id=?',
                                     [row[k] for k in fields] + [row['id']])
                    else:
                        conn.execute('INSERT INTO predicaciones (' + ', '.join(row) + ') VALUES (' + ', '.join('?' for _ in row) + ')', list(row.values()))
                load_from_connection(conn, root, public_only=False)
                conn.commit()
                print(f'Predicaciones guardadas. Respaldo anterior: {backup}')
            else:
                conn.rollback()
        except Exception:
            conn.rollback()
            raise
    return images


def add_previews(items, images):
    for item in items:
        # No contactar a YouTube antes de que el visitante abra el enlace.
        item['miniatura'] = images.get(item['id']) or LOGO
        item['imagen_institucional'] = item['miniatura'] == LOGO
