"""Importación inicial transaccional y verificable de JSON a SQLite + Markdown."""

import hashlib
import json
from datetime import datetime, timezone

from .backups import backup_database, backup_json, fingerprint, stamp
from .data import ContentError, SCHEMAS, load_data as load_json
from .database import TABLES, get_connection, initialize_database, load_from_connection, check_database


def insert(conn, table, record):
    if table not in TABLES:
        raise ContentError('Tabla de migración desconocida.')
    # Los nombres de campos provienen de constantes del migrador y esquemas validados.
    columns = ', '.join('"' + name + '"' for name in record)
    placeholders = ', '.join('?' for _ in record)
    conn.execute(f'INSERT INTO "{table}" ({columns}) VALUES ({placeholders})', tuple(record.values()))


def migrate(root, source=None):
    source = source or root / 'data'
    if not list(source.glob('*.json')):
        with get_connection(root) as conn:
            done = conn.execute('SELECT id FROM migraciones WHERE id = ?', ('json-v1',)).fetchone()
            if done:
                check_database(conn)
                return {'estado': 'Ya migrada; no se modificó ningún dato.', 'conteos': check_database(conn)['conteos']}
        raise ContentError(f'No se encontraron JSON en {source}. Indique --origen backup/json_original.')
    backup = backup_json(root, source)
    unknown = {p.stem for p in source.glob('*.json')} - SCHEMAS.keys()
    if unknown:
        raise ContentError('JSON sin esquema conocido (respaldados, no omitidos): ' + ', '.join(sorted(unknown)))
    original = load_json(root, source)
    digest = hashlib.sha256(json.dumps(fingerprint(list(source.glob('*.json'))), sort_keys=True).encode()).hexdigest()
    existed = (root / 'data/iglesia.db').exists()
    if existed:
        backup_database(root)
    initialize_database(root)
    created_files = []
    with get_connection(root, readonly=False) as conn:
        previous = conn.execute('SELECT sha256 FROM migraciones WHERE id = ?', ('json-v1',)).fetchone()
        if previous:
            if previous['sha256'] != digest:
                raise ContentError('Los JSON cambiaron después de migrar. No se sobrescribió SQLite; edite la base con admin.py.')
            return {'estado': 'Ya migrada; no se duplicaron ni sobrescribieron registros.', 'conteos': check_database(conn)['conteos']}
        if any(conn.execute(f'SELECT 1 FROM "{table}" LIMIT 1').fetchone() for table in TABLES):
            raise ContentError('La base ya contiene registros sin una migración reconocida. Se conserva; requiere conciliación manual.')

        def content_file(relative, text):
            file = root / relative
            if file.exists():
                if file.read_bytes().decode('utf-8') != text:
                    raise ContentError(f'{relative}: existe un texto distinto. No se sobrescribió.')
            else:
                file.parent.mkdir(parents=True, exist_ok=True)
                with file.open('x', encoding='utf-8', newline='') as stream:
                    stream.write(text)
                created_files.append(file)
            return relative

        try:
            conn.execute('BEGIN IMMEDIATE')
            insert(conn, 'configuracion', dict(original['configuracion'], id=1))
            church = {k: v for k, v in original['iglesia'].items() if k not in {'presentacion','historia','mision','vision','fe'}}
            for field, filename in [('presentacion','nosotros'), ('historia','historia'), ('mision','mision'), ('vision','vision')]:
                church[field + '_archivo'] = content_file(f'content/{filename}.md', original['iglesia'][field])
            insert(conn, 'iglesia', dict(church, id=1, contacto_texto=original['contactos']['texto']))
            for index, point in enumerate(original['iglesia']['fe'], 1):
                insert(conn, 'declaracion_fe', {'id': index, 'titulo': point['titulo'], 'orden': index,
                    'archivo': content_file(f'content/fe/{index:03}.md', point['texto'])})
            for table in ('paises','pastores','ministerios'):
                for index, row in enumerate(original[table]):
                    insert(conn, table, dict(row, orden=index))

            def import_contacts(owner, item):
                for field in ('correo','telefono','whatsapp'):
                    if item[field]:
                        insert(conn, 'contactos', {'congregacion_id': owner, 'tipo': field, 'valor': item[field]})
                for index, social in enumerate(item['redes']):
                    insert(conn, 'redes_sociales', dict(social, congregacion_id=owner, orden=index))

            import_contacts(None, original['contactos'])
            warnings = []
            for index, row in enumerate(original['congregaciones']):
                item = {key: value for key, value in row.items() if key not in {'pais','pastor','correo','telefono','whatsapp','redes','cultos'}}
                insert(conn, 'congregaciones', dict(item, pais_id=row['pais'], pastor_texto=row['pastor'], orden=index))
                import_contacts(row['id'], row)
                for order, horario in enumerate(row['cultos']):
                    insert(conn, 'horarios', dict(horario, congregacion_id=row['id'], orden=order))
                if row['pastor']:
                    warnings.append(f"{row['id']}: se conservó pastor_texto; no se infirió un pastor_id ni una relación.")
            for table in ('predicaciones','actividades','galeria'):
                for index, row in enumerate(original[table]):
                    item = {key: value for key, value in row.items() if key != 'congregacion'}
                    insert(conn, table, dict(item, congregacion_id=row['congregacion'], orden=index))
            recovered = load_from_connection(conn, root, public_only=False)
            if recovered != original:
                raise ContentError('La comparación completa de datos no coincide; se revirtió la migración.')
            insert(conn, 'migraciones', {'id': 'json-v1', 'sha256': digest,
                'fecha': datetime.now(timezone.utc).isoformat(), 'respaldo': backup.relative_to(root).as_posix()})
            check_database(conn)
            conn.commit()
        except Exception:
            conn.rollback()
            for file in created_files:
                if file.resolve().is_relative_to((root / 'content').resolve()):
                    file.unlink()
            raise
        return {'estado': 'Migración completada; igualdad completa con JSON verificada.',
                'conteos': check_database(conn)['conteos'], 'respaldo_json': backup.relative_to(root).as_posix(),
                'advertencias': warnings, 'errores': 0}


def archive_json(root):
    """Mueve originales solo después de comparar todos los campos con SQLite."""
    files = list((root / 'data').glob('*.json'))
    if not files:
        return None
    original = load_json(root)
    with get_connection(root) as conn:
        if load_from_connection(conn, root, public_only=False) != original:
            raise ContentError('No se archivaron JSON: los datos actuales difieren de los originales.')
    backup_json(root, root / 'data')
    destination = root / 'backup/json_original' / ('archivados_' + stamp())
    destination.mkdir(parents=True)
    for file in files:
        if file.resolve().parent != (root / 'data').resolve() or not destination.resolve().is_relative_to(root.resolve()):
            raise ContentError('Ruta de archivo fuera del proyecto; no se movió.')
        file.rename(destination / file.name)
    return destination
