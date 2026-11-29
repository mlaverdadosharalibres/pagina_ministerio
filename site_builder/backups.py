"""Respaldos versionados sin sobrescritura; SQLite usa su API de backup."""

import hashlib
import json
import shutil
import sqlite3
from contextlib import closing
from datetime import datetime
from uuid import uuid4

from .database import get_connection


def stamp():
    return datetime.now().strftime('%Y%m%d_%H%M%S_%f') + '_' + uuid4().hex[:8]


def fingerprint(files):
    return {file.name: hashlib.sha256(file.read_bytes()).hexdigest() for file in sorted(files)}


def backup_json(root, source):
    files = list(source.glob('*.json'))
    hashes = fingerprint(files)
    base = root / 'backup/json_original'
    if base.exists() and fingerprint(list(base.glob('*.json'))) == hashes:
        return base
    destination = base if not base.exists() else base / stamp()
    destination.mkdir(parents=True)
    for file in files:
        shutil.copy2(file, destination / file.name)
    (destination / 'SHA256.txt').write_text('\n'.join(f'{digest}  {name}' for name, digest in hashes.items()) + '\n', encoding='utf-8')
    return destination


def backup_database(root):
    destination = root / 'backup/database' / ('iglesia_' + stamp())
    destination.mkdir(parents=True)
    file = destination / 'iglesia.db'
    with get_connection(root) as source, closing(sqlite3.connect(file)) as target:
        target.execute('PRAGMA foreign_keys = ON')
        source.backup(target)
        if target.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise ValueError('La copia SQLite no pasó la verificación de integridad.')
    # Los textos son parte del contenido y deben poder restaurarse junto a la base.
    if (root / 'content').exists():
        shutil.copytree(root / 'content', destination / 'content')
    manifest = {'fecha': datetime.now().isoformat(), 'sqlite': 'iglesia.db',
                'content': 'content/', 'nota': 'Los archivos multimedia se respaldan con assets/ en el control de versiones.'}
    (destination / 'respaldo.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    return file
