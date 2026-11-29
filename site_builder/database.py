"""Acceso SQLite centralizado. Los valores siempre se pasan como parámetros."""

import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path

from .data import ContentError, SCHEMAS, validate_payload

TABLES = ('configuracion', 'iglesia', 'declaracion_fe', 'paises', 'congregaciones',
          'pastores', 'pastores_congregaciones', 'ministerios', 'ministerios_congregaciones',
          'horarios', 'contactos', 'redes_sociales', 'predicaciones', 'actividades', 'galeria', 'migraciones')
EDITABLE_TABLES = tuple(name for name in TABLES if name != 'migraciones')
SCHEMA_VERSION = 2


@contextmanager
def get_connection(root, *, readonly=True, create=False):
    path = Path(root).resolve() / 'data' / 'iglesia.db'
    if not create and not path.is_file():
        raise ContentError('Falta data/iglesia.db. Ejecute scripts/inicializar_db.py y la migración.')
    mode = 'rwc' if create else ('ro' if readonly else 'rw')
    try:
        connection = sqlite3.connect(path.as_uri() + '?mode=' + mode, uri=True, timeout=10)
    except sqlite3.Error as exc:
        raise ContentError(f'No se puede abrir data/iglesia.db: {exc}') from exc
    connection.row_factory = sqlite3.Row
    connection.execute('PRAGMA foreign_keys = ON')
    if readonly:
        connection.execute('PRAGMA query_only = ON')
    try:
        yield connection
    except sqlite3.Error as exc:
        raise ContentError(f'data/iglesia.db: {exc}') from exc
    finally:
        connection.close()


def initialize_database(root):
    (Path(root) / 'data').mkdir(parents=True, exist_ok=True)
    with get_connection(root, readonly=False, create=True) as conn:
        version = conn.execute('PRAGMA user_version').fetchone()[0]
        if version not in (0, 1, SCHEMA_VERSION):
            raise ContentError(f'Versión SQLite de esquema no admitida: {version}')
        upgrade = ''
        if version == 1:
            from .backups import backup_database
            backup_database(root)
            # Compatibilidad de restauración: estos nombres pertenecen al esquema anterior.
            upgrade = '''ALTER TABLE sermones RENAME TO predicaciones;
                DROP INDEX IF EXISTS sermones_congregacion_fecha;
                UPDATE predicaciones SET id = replace(id, 'sermon-', 'predicacion-');'''
        sql = Path(__file__).with_name('schema.sql').read_text(encoding='utf-8')
        try:
            conn.executescript('BEGIN IMMEDIATE;\n' + upgrade + '\n' + sql + '\nPRAGMA user_version = 2;')
            check_database(conn)
            conn.commit()
        except sqlite3.Error:
            conn.rollback()
            raise
        check_database(conn)


def check_database(conn):
    if conn.execute('PRAGMA foreign_keys').fetchone()[0] != 1:
        raise ContentError('Las claves foráneas deben estar activadas.')
    if conn.execute('PRAGMA user_version').fetchone()[0] != SCHEMA_VERSION:
        raise ContentError('Versión de esquema anterior o desconocida; ejecute scripts/inicializar_db.py. No se modificó la base.')
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    missing = set(TABLES) - tables
    if missing:
        raise ContentError('Faltan tablas: ' + ', '.join(sorted(missing)))
    integrity = [row[0] for row in conn.execute('PRAGMA integrity_check')]
    if integrity != ['ok']:
        raise ContentError('Integridad SQLite: ' + '; '.join(integrity))
    violations = [tuple(row) for row in conn.execute('PRAGMA foreign_key_check')]
    if violations:
        raise ContentError(f'Relaciones huérfanas: {violations}')
    return {'integrity_check': 'ok', 'foreign_keys': 1, 'foreign_key_check': [],
            'conteos': {name: conn.execute(f'SELECT count(*) FROM "{name}"').fetchone()[0] for name in TABLES}}


def rows(conn, table):
    # Identificadores limitados a constantes; nunca se interpolan valores del usuario.
    if table not in TABLES:
        raise ContentError(f'Tabla no admitida: {table}')
    order = 'orden, rowid' if table in {'paises','congregaciones','pastores','ministerios','horarios','predicaciones','actividades','galeria','declaracion_fe','redes_sociales'} else 'rowid'
    return [dict(row) for row in conn.execute(f'SELECT * FROM "{table}" ORDER BY {order}')]


def read_content(root, relative):
    path = (Path(root) / relative).resolve()
    if not relative.startswith('content/') or '..' in Path(relative).parts or '\\' in relative or path.suffix != '.md' or not path.is_relative_to((Path(root) / 'content').resolve()):
        raise ContentError(f'Ruta de texto no válida: {relative}. Use content/*.md.')
    try:
        with path.open(encoding='utf-8', newline='') as stream:
            return stream.read()
    except (OSError, UnicodeError) as exc:
        raise ContentError(f'{relative}: no se puede leer el texto UTF-8 ({exc})') from exc


def load_from_connection(conn, root, *, public_only=True):
    """Adapta el modelo relacional al contrato existente de las plantillas."""
    check_database(conn)
    tables = {table: rows(conn, table) for table in TABLES}
    if len(tables['configuracion']) != 1 or len(tables['iglesia']) != 1:
        raise ContentError('Falta información institucional. Migre los JSON o complete configuracion e iglesia.')
    config, institution = tables['configuracion'][0], tables['iglesia'][0]
    data = {'configuracion': {k: config[k] for k in SCHEMAS['configuracion']}}
    data['configuracion']['publicado'] = bool(config['publicado'])
    church = {key: institution[key] for key in ('nombre','nombre_corto','lema','referencia','identidad')}
    for key in ('presentacion','historia','mision','vision'):
        church[key] = read_content(root, institution[key + '_archivo'])
    church['fe'] = [{'titulo': item['titulo'], 'texto': read_content(root, item['archivo'])} for item in tables['declaracion_fe']]
    data['iglesia'] = church

    def contacts(owner):
        result = {'correo': '', 'telefono': '', 'whatsapp': ''}
        result.update({r['tipo']: r['valor'] for r in tables['contactos'] if r['congregacion_id'] == owner})
        result['redes'] = [{k: row[k] for k in ('nombre','url')} for row in tables['redes_sociales'] if row['congregacion_id'] == owner]
        return result

    data['contactos'] = dict(contacts(None), texto=institution['contacto_texto'])
    aliases = {'pais': 'pais_id', 'congregacion': 'congregacion_id', 'pastor': 'pastor_texto'}
    for table in ('paises','congregaciones','pastores','ministerios','predicaciones','actividades','galeria'):
        data[table] = []
        for row in tables[table]:
            item = {key: row[aliases.get(key, key)] for key in SCHEMAS[table][0]
                    if key not in {'redes','cultos','telefono','whatsapp','correo'}}
            item['ejemplo'] = bool(item['ejemplo'])
            if table == 'congregaciones':
                item.update(contacts(row['id']))
                item['cultos'] = [{k: r[k] for k in ('dia','hora','nombre')} for r in tables['horarios'] if r['congregacion_id'] == row['id']]
            data[table].append(item)
    # También valida registros inactivos: ocultarlos no debe esconder errores.
    validate_payload(data, root)
    if not public_only:
        return data
    flags = {'paises':'activo','congregaciones':'activa','pastores':'activo',
             'ministerios':'activo','predicaciones':'publicado','actividades':'publicada','galeria':'publicada'}
    for table, flag in flags.items():
        visible = {r['id'] for r in tables[table] if r[flag]}
        data[table] = [r for r in data[table] if r['id'] in visible]
    countries = {r['id'] for r in data['paises']}
    data['congregaciones'] = [r for r in data['congregaciones'] if r['pais'] in countries]
    churches = {r['id'] for r in data['congregaciones']}
    for table in ('predicaciones','actividades','galeria'):
        data[table] = [r for r in data[table] if r['congregacion'] in churches]
    pastors = {r['id']: r for r in data['pastores']}
    ministries = {r['id']: r for r in data['ministerios']}
    for row in data['congregaciones']:
        linked = [pastors[r['pastor_id']]['nombre'] for r in tables['pastores_congregaciones'] if r['congregacion_id'] == row['id'] and r['pastor_id'] in pastors]
        if linked:
            row['pastor'] = '; '.join(linked)
        row['ministerios_locales'] = [ministries[r['ministerio_id']] for r in tables['ministerios_congregaciones'] if r['congregacion_id'] == row['id'] and r['ministerio_id'] in ministries]
        row['cultos'] = [{k: r[k] for k in ('dia','hora','nombre')} for r in tables['horarios'] if r['congregacion_id'] == row['id'] and r['activo']]
    predicacion_pastors = {r['id']: r['pastor_id'] for r in tables['predicaciones']}
    for predicacion in data['predicaciones']:
        if predicacion_pastors[predicacion['id']] in pastors:
            predicacion['predicador'] = pastors[predicacion_pastors[predicacion['id']]]['nombre']
    return data


def load_data(root):
    with get_connection(root) as conn:
        conn.execute('BEGIN')
        return load_from_connection(conn, root)


def get_paises(root):
    return load_data(root)['paises']


def get_congregaciones(root):
    return load_data(root)['congregaciones']


def get_congregaciones_por_pais(root, pais_id):
    with get_connection(root) as conn:
        ids = {r[0] for r in conn.execute('SELECT id FROM congregaciones WHERE pais_id = ?', (pais_id,))}
        return [r for r in load_from_connection(conn, root)['congregaciones'] if r['id'] in ids]


def get_congregacion(root, congregacion_id):
    return next((r for r in get_congregaciones(root) if r['id'] == congregacion_id), None)


def get_pastores(root):
    return load_data(root)['pastores']


def get_ministerios(root):
    return load_data(root)['ministerios']


def get_horarios(root, congregacion_id):
    church = get_congregacion(root, congregacion_id)
    return church['cultos'] if church else []


def get_predicaciones_recientes(root, limite=3):
    return sorted(load_data(root)['predicaciones'], key=lambda r: r['fecha'], reverse=True)[:max(0, limite)]


def get_actividades_futuras(root, hoy=None):
    today = hoy or date.today().isoformat()
    return sorted((r for r in load_data(root)['actividades'] if not r['fecha'] or r['fecha'] >= today), key=lambda r: r['fecha'] or '9999')
