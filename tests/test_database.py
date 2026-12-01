"""Pruebas de almacenamiento y migración, siempre en proyectos temporales."""

import contextlib
import io
import json
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import build
from site_builder.admin import modify
from site_builder.backups import backup_database
from site_builder.content import render_markdown
from site_builder.data import ContentError, load_data as load_json
from site_builder.database import (get_connection, initialize_database, check_database,
    load_data, load_from_connection, get_congregaciones_por_pais, get_congregacion,
    get_predicaciones_recientes, get_actividades_futuras)
from site_builder.migration import migrate, archive_json

SOURCE = Path(__file__).resolve().parents[1]


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        for name in ('assets', 'templates', 'server'):
            shutil.copytree(SOURCE / name, self.root / name)
        shutil.copytree(SOURCE / 'tests/fixtures/legacy', self.root / 'data')
        self.original = load_json(self.root)
        self.report = migrate(self.root)
        for name in ('declaracion-fe.json', 'contacto-fe.json', 'preaching-feed.json'):
            shutil.copyfile(SOURCE / 'content' / name, self.root / 'content' / name)

    def tearDown(self):
        self.temp.cleanup()

    def raw(self):
        with get_connection(self.root) as conn:
            return load_from_connection(conn, self.root, public_only=False)

    def generate(self):
        with patch.object(build, 'ROOT', self.root), contextlib.redirect_stdout(io.StringIO()):
            return build.build()

    def test_lossless_import_and_byte_exact_backup(self):
        self.assertEqual(self.raw(), self.original)
        for source in (self.root / 'data').glob('*.json'):
            self.assertEqual(source.read_bytes(), (self.root / 'backup/json_original' / source.name).read_bytes())

    def test_integrity_foreign_keys_and_tables(self):
        with get_connection(self.root) as conn:
            report = check_database(conn)
        self.assertEqual(report['integrity_check'], 'ok')
        self.assertEqual(report['foreign_keys'], 1)
        self.assertEqual(report['foreign_key_check'], [])
        self.assertEqual(len(report['conteos']), 16)

    def test_upgrade_v1_preserves_publications_and_is_idempotent(self):
        expected = self.raw()
        with get_connection(self.root, readonly=False) as conn:
            conn.executescript('''ALTER TABLE predicaciones RENAME TO sermones;
                DROP INDEX predicaciones_congregacion_fecha;
                CREATE INDEX sermones_congregacion_fecha ON sermones(congregacion_id, fecha);
                UPDATE sermones SET id = replace(id, 'predicacion-', 'sermon-');
                PRAGMA user_version = 1;''')
        initialize_database(self.root)
        initialize_database(self.root)
        self.assertEqual(self.raw(), expected)
        self.assertTrue(list((self.root / 'backup/database').glob('*/iglesia.db')))
        self.generate()
        self.assertTrue((self.root / 'dist/predicaciones.html').exists())
        for file in (self.root / 'dist').glob('*.html'):
            self.assertNotRegex(file.read_text(encoding='utf-8').lower(), r'serm[oó]n')

    def test_initialization_and_import_are_idempotent(self):
        initialize_database(self.root)
        initialize_database(self.root)
        migrate(self.root)
        migrate(self.root)
        self.assertEqual(self.raw(), self.original)

    def test_rerun_import_preserves_later_database_edits(self):
        modify(self.root, 'congregaciones', {'ciudad': 'Texto editado'}, {'id': 'congregacion-ejemplo-a'})
        migrate(self.root)
        self.assertEqual(self.raw()['congregaciones'][0]['ciudad'], 'Texto editado')

    def test_changed_json_does_not_overwrite_database(self):
        file = self.root / 'data/paises.json'
        changed = json.loads(file.read_text(encoding='utf-8'))
        changed[0]['nombre'] = 'Nombre modificado'
        file.write_text(json.dumps(changed), encoding='utf-8')
        with self.assertRaisesRegex(ContentError, 'cambiaron'):
            migrate(self.root)
        self.assertEqual(self.raw(), self.original)
        self.assertGreater(len(list((self.root / 'backup/json_original').glob('*/paises.json'))), 0)

    def test_unknown_json_is_backed_up_and_not_silently_ignored(self):
        (self.root / 'data/desconocido.json').write_text('{}', encoding='utf-8')
        with self.assertRaisesRegex(ContentError, 'sin esquema'):
            migrate(self.root)
        self.assertTrue(list((self.root / 'backup/json_original').glob('*/desconocido.json')))

    def test_failed_import_rolls_back_and_preserves_existing_text(self):
        (self.root / 'data/iglesia.db').unlink()
        (self.root / 'content/historia.md').write_text('Texto que no debe reemplazarse', encoding='utf-8')
        with self.assertRaisesRegex(ContentError, 'texto distinto'):
            migrate(self.root)
        with get_connection(self.root) as conn:
            self.assertEqual(conn.execute('SELECT count(*) FROM configuracion').fetchone()[0], 0)
        self.assertEqual((self.root / 'content/historia.md').read_text(), 'Texto que no debe reemplazarse')

    def test_foreign_keys_reject_orphans(self):
        with self.assertRaisesRegex(ContentError, 'FOREIGN KEY'):
            modify(self.root, 'congregaciones', {'pais_id': 'inexistente'}, {'id': 'congregacion-ejemplo-a'})
        self.assertEqual(self.raw(), self.original)

    def test_invalid_calendar_date_is_rolled_back(self):
        with self.assertRaisesRegex(ContentError, 'fecha'):
            modify(self.root, 'predicaciones', {'fecha': '2026-02-30'}, {'id': 'predicacion-ejemplo'})
        self.assertEqual(self.raw()['predicaciones'][0]['fecha'], '')

    def test_invalid_time_and_image_are_rolled_back(self):
        with self.assertRaises(ContentError):
            modify(self.root, 'horarios', {'congregacion_id':'congregacion-ejemplo-a','nombre':'Prueba','dia':'Domingo','hora':'29:00'})
        with self.assertRaises(ContentError):
            modify(self.root, 'congregaciones', {'foto':'assets/no-existe.webp'}, {'id':'congregacion-ejemplo-a'})
        self.assertEqual(self.raw(), self.original)

    def test_editor_requires_exact_primary_key_and_known_columns(self):
        for keys in ({}, {'pais_id':'ejemplo-a'}, {'id':'no-existe'}):
            with self.assertRaises(ContentError):
                modify(self.root, 'congregaciones', {'nombre':'Prueba'}, keys)
        with self.assertRaises(ContentError):
            modify(self.root, 'congregaciones', {'nombre"; DROP TABLE paises;--':'Prueba'}, {'id':'congregacion-ejemplo-a'})

    def test_values_are_parameterized(self):
        text = "Nombre'; DROP TABLE paises;--"
        modify(self.root, 'congregaciones', {'nombre':text}, {'id':'congregacion-ejemplo-a'})
        self.assertEqual(get_congregacion(self.root, 'congregacion-ejemplo-a')['nombre'], text)
        self.assertEqual(get_congregaciones_por_pais(self.root, "' OR 1=1 --"), [])
        self.assertEqual(len(self.raw()['paises']), 2)

    def test_read_connections_cannot_write(self):
        with self.assertRaisesRegex(ContentError, 'readonly'):
            with get_connection(self.root) as conn:
                conn.execute('DELETE FROM paises')

    def test_backup_is_unique_consistent_and_includes_markdown(self):
        first, second = backup_database(self.root), backup_database(self.root)
        self.assertNotEqual(first, second)
        self.assertTrue((first.parent / 'content/historia.md').is_file())
        modify(self.root, 'congregaciones', {'nombre':'Cambio'}, {'id':'congregacion-ejemplo-a'})
        with contextlib.closing(sqlite3.connect(first)) as conn:
            conn.execute('PRAGMA foreign_keys=ON')
            self.assertEqual(conn.execute('PRAGMA integrity_check').fetchone()[0], 'ok')
            self.assertEqual(conn.execute('SELECT nombre FROM congregaciones ORDER BY orden LIMIT 1').fetchone()[0], self.original['congregaciones'][0]['nombre'])

    def test_json_can_be_archived_and_build_uses_only_sqlite(self):
        archived = archive_json(self.root)
        self.assertEqual(len(list(archived.glob('*.json'))), 10)
        self.assertFalse(list((self.root / 'data').glob('*.json')))
        self.assertEqual(self.generate(), 11)
        migrate(self.root)
        self.assertFalse(list((self.root / 'dist').rglob('*.db')))
        self.assertEqual({p.relative_to(self.root / 'dist').as_posix() for p in (self.root / 'dist').rglob('*.json')}, {'api/doctrine.json', 'api/options.json', 'api/preaching-feed.json'})

    def test_archive_refuses_when_database_differs(self):
        modify(self.root, 'congregaciones', {'nombre':'Cambio'}, {'id':'congregacion-ejemplo-a'})
        with self.assertRaises(ContentError):
            archive_json(self.root)
        self.assertEqual(len(list((self.root / 'data').glob('*.json'))), 10)

    def test_missing_database_is_not_created_by_build(self):
        (self.root / 'data/iglesia.db').unlink()
        with self.assertRaisesRegex(ContentError, 'Falta data/iglesia.db'):
            self.generate()
        self.assertFalse((self.root / 'data/iglesia.db').exists())

    def test_inactive_country_hides_dependent_pages_and_links(self):
        modify(self.root, 'paises', {'activo':0}, {'id':'ejemplo-a'})
        self.assertEqual(self.generate(), 10)
        data = load_data(self.root)
        self.assertEqual(len(data['congregaciones']), 1)
        self.assertEqual(data['predicaciones'], [])

    def test_shared_pastor_and_ministry_relations(self):
        modify(self.root, 'pastores', {'id':'prueba','nombre':'[EJEMPLO] Pastor de prueba','cargo':'Prueba','descripcion':'Solo prueba','ejemplo':1})
        for church in ('congregacion-ejemplo-a','congregacion-ejemplo-b'):
            modify(self.root, 'pastores_congregaciones', {'pastor_id':'prueba','congregacion_id':church})
            modify(self.root, 'ministerios_congregaciones', {'ministerio_id':'ministerio-ejemplo','congregacion_id':church})
            item = get_congregacion(self.root, church)
            self.assertEqual(item['pastor'], '[EJEMPLO] Pastor de prueba')
            self.assertEqual(len(item['ministerios_locales']), 1)
        self.assertEqual(self.generate(), 11)

    def test_queries_for_recent_and_future_content(self):
        self.assertEqual(len(get_predicaciones_recientes(self.root)), 1)
        self.assertEqual(len(get_actividades_futuras(self.root, '2026-09-29')), 1)
        modify(self.root, 'actividades', {'fecha':'2020-01-01'}, {'id':'actividad-ejemplo'})
        self.assertEqual(get_actividades_futuras(self.root, '2026-09-29'), [])

    def test_add_country_and_congregation_directly_to_sqlite(self):
        archive_json(self.root)
        modify(self.root, 'paises', {'id':'nuevo','nombre':'[EJEMPLO] Otro país','ejemplo':1})
        modify(self.root, 'congregaciones', {'id':'nueva','nombre':'[EJEMPLO] Otra congregación',
            'pais_id':'nuevo','descripcion':'Ficha creada únicamente para esta prueba.','ejemplo':1})
        self.assertEqual(self.generate(), 12)
        self.assertTrue((self.root / 'dist/congregacion-nueva.html').exists())

    def test_markdown_renders_and_blocks_unsafe_links(self):
        rendered = str(render_markdown('# Título\n\n**Fe** y esperanza.\n\n<script>alert(1)</script>', self.root))
        self.assertIn('<strong>Fe</strong>', rendered)
        self.assertNotIn('<script>', rendered)
        self.assertNotIn('<h1>', rendered)
        with self.assertRaises(ContentError):
            render_markdown('[enlace](javascript:alert)', self.root)

    def test_content_edit_appears_without_database_reimport(self):
        (self.root / 'content/historia.md').write_text('**Historia editada**\n\nSegundo párrafo.', encoding='utf-8')
        self.generate()
        html = (self.root / 'dist/nosotros.html').read_text(encoding='utf-8')
        self.assertIn('<strong>Historia editada</strong>', html)
        self.assertIn('<p>Segundo párrafo.</p>', html)

    def test_missing_markdown_preserves_last_build(self):
        self.generate()
        old = (self.root / 'dist/index.html').read_bytes()
        (self.root / 'content/historia.md').unlink()
        with self.assertRaises(ContentError):
            self.generate()
        self.assertEqual(old, (self.root / 'dist/index.html').read_bytes())

    def test_multiline_unicode_is_preserved_exactly(self):
        (self.root / 'data/iglesia.db').unlink()
        shutil.rmtree(self.root / 'content')
        path = self.root / 'data/iglesia.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        data['historia'] = 'Año y misión\r\nPárrafo con ñ.\n\nÚltima línea.'
        path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        migrate(self.root)
        self.assertEqual(self.raw()['iglesia']['historia'], data['historia'])
