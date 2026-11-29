"""Importación de enlaces en una copia temporal del proyecto."""

import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from site_builder.data import ContentError
from site_builder.database import get_connection
from site_builder.links import sync_links, load_principal_pastor

SOURCE = Path(__file__).resolve().parents[1]


class LinkTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        for name in ('data', 'content', 'assets'):
            shutil.copytree(SOURCE / name, self.root / name)
        with get_connection(self.root) as conn:
            self.owner = conn.execute('SELECT id FROM congregaciones LIMIT 1').fetchone()[0]

    def tearDown(self):
        self.temp.cleanup()

    def write(self, text):
        (self.root / 'enlaces.ini').write_text(text, encoding='utf-8-sig')

    def snapshot(self):
        with get_connection(self.root) as conn:
            return [tuple(r) for r in conn.execute('SELECT * FROM redes_sociales')], [tuple(r) for r in conn.execute('SELECT id, mapa FROM congregaciones')]

    def test_persist_update_remove_and_idempotence(self):
        self.write(f'[ministerio]\nyoutube = https://youtube.com/@ministerio\n[{self.owner}]\nmapa = "https://example.com/map?q=a%20b&x=1#lugar"\nfacebook = https://facebook.com/local\n')
        self.assertTrue(sync_links(self.root))
        with get_connection(self.root) as conn:
            self.assertEqual(conn.execute('SELECT mapa FROM congregaciones WHERE id=?', (self.owner,)).fetchone()[0], 'https://example.com/map?q=a%20b&x=1#lugar')
            self.assertEqual(conn.execute("SELECT url FROM redes_sociales WHERE congregacion_id IS NULL AND nombre='YouTube'").fetchone()[0], 'https://youtube.com/@ministerio')
        with patch('site_builder.links.backup_database') as backup:
            self.assertFalse(sync_links(self.root))
            backup.assert_not_called()
        self.write(f'[{self.owner}]\nfacebook = https://facebook.com/nuevo\nmapa =\n')
        self.assertTrue(sync_links(self.root))
        self.write(f'[{self.owner}]\nfacebook =\n')
        sync_links(self.root)
        with get_connection(self.root) as conn:
            self.assertFalse(conn.execute("SELECT 1 FROM redes_sociales WHERE congregacion_id=? AND nombre='Facebook'", (self.owner,)).fetchall())
            self.assertEqual(conn.execute('SELECT mapa FROM congregaciones WHERE id=?', (self.owner,)).fetchone()[0], '')
            self.assertTrue(conn.execute("SELECT 1 FROM redes_sociales WHERE congregacion_id IS NULL AND nombre='YouTube'").fetchall())

    def test_invalid_input_never_partially_saves(self):
        before = self.snapshot()
        for invalid in ('tiktok = javascript:alert(1)', 'typo = https://example.com', '[desconocida]\nmapa = https://example.com', 'facebook = https://a.com\nfacebook = https://b.com'):
            self.write(f'[{self.owner}]\nmapa = https://example.com/map\n{invalid}\n')
            with self.assertRaises(ContentError):
                sync_links(self.root)
            self.assertEqual(self.snapshot(), before)

    def test_validation_failure_rolls_back(self):
        before = self.snapshot()
        self.write(f'[{self.owner}]\nmapa = https://example.com/map\n')
        with patch('site_builder.links.load_from_connection', side_effect=ContentError('invalid')):
            with self.assertRaises(ContentError):
                sync_links(self.root)
        self.assertEqual(self.snapshot(), before)
        self.assertTrue(list((self.root / 'backup/database').glob('*/iglesia.db')))

    def test_missing_file_preserves_database(self):
        before = self.snapshot()
        self.assertFalse(sync_links(self.root))
        self.assertEqual(self.snapshot(), before)

    def test_editorial_fields_and_schedules(self):
        self.write(f'[ministerio]\nnombre = Ministerio de prueba\n[{self.owner}]\nnombre = Santiago de Chile\npais = Chile\nregion = Metropolitana\nciudad = Santiago\npastor = Pastor Hugo Albornoz\ndireccion = Roberto Espinoza 1385\ndescripcion = Congregación en Santiago.\nejemplo = 0\nhorarios = Martes | 19:30 | Culto; Jueves | 19:30 | Culto; Domingo | 11:00 | Culto\n')
        self.assertTrue(sync_links(self.root))
        self.assertFalse(sync_links(self.root))
        with get_connection(self.root) as conn:
            row = conn.execute('SELECT nombre, pastor_texto, ejemplo FROM congregaciones WHERE id=?', (self.owner,)).fetchone()
            self.assertEqual(tuple(row), ('Santiago de Chile', 'Pastor Hugo Albornoz', 0))
            self.assertEqual(conn.execute('SELECT count(*) FROM horarios WHERE congregacion_id=?', (self.owner,)).fetchone()[0], 3)

        self.write(f'[{self.owner}]\nnombre = No debe guardarse\nhorarios = Domingo | 29:99 | Culto\n')
        with self.assertRaises(ContentError):
            sync_links(self.root)
        with get_connection(self.root) as conn:
            self.assertEqual(conn.execute('SELECT nombre FROM congregaciones WHERE id=?', (self.owner,)).fetchone()[0], 'Santiago de Chile')
            self.assertEqual(conn.execute('SELECT count(*) FROM horarios WHERE congregacion_id=?', (self.owner,)).fetchone()[0], 3)

    def test_principal_pastor_is_separate_and_persistent(self):
        before = self.snapshot()
        self.write('[pastor_principal]\nnombre = Pastor de prueba\ndescripcion = Presentación\nyoutube = https://youtube.com/@prueba\nfacebook =\n')
        self.assertTrue(sync_links(self.root))
        self.assertEqual(self.snapshot(), before)
        pastor = load_principal_pastor(self.root)
        self.assertEqual(pastor['nombre'], 'Pastor de prueba')
        self.assertIn({'nombre': 'YouTube', 'url': 'https://youtube.com/@prueba'}, pastor['redes'])
        self.assertFalse(sync_links(self.root))
        self.write('[pastor_principal]\nnombre = Otro nombre\nyoutube = javascript:alert(1)\n')
        with self.assertRaises(ContentError):
            sync_links(self.root)
        self.assertEqual(load_principal_pastor(self.root), pastor)

        (self.root / 'enlaces.ini').unlink()
        self.assertFalse(sync_links(self.root))
        self.assertEqual(load_principal_pastor(self.root), pastor)

    def test_photo_filename_for_church_and_pastor(self):
        folder = self.root / 'assets/images/fotos'
        folder.mkdir(parents=True, exist_ok=True)
        # La validación comprueba la ruta; el archivo de prueba no se renderiza.
        (folder / 'prueba.png').write_bytes(b'test image path')
        self.write(f'[{self.owner}]\nfoto = prueba.png\n[pastor_principal]\nnombre = Pastor\nfoto = prueba.png\n')
        self.assertTrue(sync_links(self.root))
        self.assertEqual(load_principal_pastor(self.root)['foto'], 'assets/images/fotos/prueba.png')
        with get_connection(self.root) as conn:
            self.assertEqual(conn.execute('SELECT foto FROM congregaciones WHERE id=?', (self.owner,)).fetchone()[0], 'assets/images/fotos/prueba.png')
        self.write('[pastor_principal]\nfoto = inexistente.jpg\n')
        with self.assertRaises(ContentError):
            sync_links(self.root)
        self.assertEqual(load_principal_pastor(self.root)['foto'], 'assets/images/fotos/prueba.png')


if __name__ == '__main__':
    unittest.main()
