"""Importación transaccional, enlaces de video y presentación sin reproductor."""
import contextlib
import io
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import build
from site_builder.data import ContentError
from site_builder.database import get_connection, load_data
from site_builder.preaching import sync_preaching, video_id, add_previews, LOGO

SOURCE = Path(__file__).resolve().parents[1]


class PreachingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        for folder in ('data', 'content', 'assets', 'templates', 'server'):
            shutil.copytree(SOURCE / folder, self.root / folder)
        with get_connection(self.root) as conn:
            self.owner = conn.execute('SELECT id FROM congregaciones LIMIT 1').fetchone()[0]

    def tearDown(self):
        self.temp.cleanup()

    def write(self, text):
        (self.root / 'predicaciones.ini').write_text('[ajustes]\ncongregacion = ' + self.owner + '\n' + text, encoding='utf-8-sig')

    def snapshot(self):
        with get_connection(self.root) as conn:
            return [tuple(r) for r in conn.execute('SELECT * FROM predicaciones ORDER BY id')]

    def test_video_formats_and_rejection_of_channels(self):
        for url in ('https://youtu.be/abcdefghijk?si=test', 'https://www.youtube.com/watch?v=abcdefghijk&t=20',
                    'https://youtube.com/shorts/abcdefghijk', 'https://youtube.com/live/abcdefghijk'):
            self.assertEqual(video_id(url), 'abcdefghijk')
        for url in ('https://youtube.com/@canal', 'https://youtube.com/playlist?list=x',
                    'https://youtube.com.evil.test/watch?v=abcdefghijk', 'http://youtu.be/abcdefghijk',
                    'https://youtu.be:no/abcdefghijk', 'https://youtu.be/short'):
            self.assertIsNone(video_id(url))

    def test_minimal_entry_update_visibility_and_idempotence(self):
        self.write('[prueba-video]\ntitulo = Título autorizado\nyoutube = https://youtu.be/abcdefghijk\n')
        sync_preaching(self.root)
        with patch('site_builder.preaching.backup_database') as backup:
            sync_preaching(self.root)
            backup.assert_not_called()
        found = next(r for r in load_data(self.root)['predicaciones'] if r['id'] == 'prueba-video')
        self.assertEqual(found['titulo'], 'Título autorizado')
        self.write('[prueba-video]\npublicado = 0\n')
        sync_preaching(self.root)
        self.assertNotIn('prueba-video', [r['id'] for r in load_data(self.root)['predicaciones']])
        self.write('')
        sync_preaching(self.root)
        self.assertTrue(any(r[0] == 'prueba-video' for r in self.snapshot()))

    def test_invalid_batch_rolls_back(self):
        before = self.snapshot()
        self.write('[primera]\ntitulo = Prueba\nyoutube = https://youtu.be/abcdefghijk\n'
                   '[segunda]\ntitulo = Prueba dos\nyoutube = https://youtu.be/lmnopqrstuv\nfecha = 2026-02-30\n')
        with self.assertRaises(ContentError):
            sync_preaching(self.root)
        self.assertEqual(self.snapshot(), before)

    def test_local_image_validation_and_preview(self):
        self.write('[prueba-video]\ntitulo = Prueba\nyoutube = https://youtu.be/abcdefghijk\nimagen = ' + LOGO + '\n')
        images = sync_preaching(self.root)
        items = load_data(self.root)['predicaciones']
        add_previews(items, images)
        self.assertEqual(next(r for r in items if r['id'] == 'prueba-video')['miniatura'], LOGO)
        before = self.snapshot()
        self.write('[prueba-video]\nimagen = ../private.png\n')
        with self.assertRaises(ContentError):
            sync_preaching(self.root)
        self.assertEqual(self.snapshot(), before)

    def test_build_uses_automatic_feed_instead_of_editorial_videos(self):
        self.write('[prueba-video]\ntitulo = Título autorizado\nyoutube = https://youtu.be/abcdefghijk\npredicador = Persona distinta\n')
        with patch.object(build, 'ROOT', self.root), contextlib.redirect_stdout(io.StringIO()):
            build.build()
        html = (self.root / 'dist/predicaciones.html').read_text(encoding='utf-8')
        self.assertIn('data-preaching-search', html)
        self.assertIn('data-preaching-grid', html)
        self.assertIn('https://i.ytimg.com', html)
        self.assertIn('src="' + LOGO + '"', html)
        self.assertNotIn('href="https://youtu.be/abcdefghijk"', html)
        self.assertNotIn('id="categoria"', html)
        self.assertNotIn('<audio', html)
        self.assertNotIn('<iframe', html)
        self.assertFalse((self.root / 'dist/predicaciones.ini').exists())

    def test_missing_file_does_not_change_database(self):
        before = self.snapshot()
        self.assertEqual(sync_preaching(self.root), {})
        self.assertEqual(self.snapshot(), before)

    def test_indented_section_name_and_local_date_are_imported(self):
        with get_connection(self.root) as conn:
            name = conn.execute('SELECT nombre FROM congregaciones WHERE id=?', (self.owner,)).fetchone()[0]
        self.write(' [prueba-sangria]\n titulo = Prueba de espacios\n'
                   ' youtube = https://youtu.be/abcdefghijk\n'
                   f' congregacion = {name}\n fecha = 23-10-2026\n')
        sync_preaching(self.root)
        with get_connection(self.root) as conn:
            row = conn.execute('SELECT titulo, fecha, congregacion_id FROM predicaciones WHERE id=?', ('prueba-sangria',)).fetchone()
        self.assertEqual(tuple(row), ('Prueba de espacios', '2026-10-23', self.owner))

    def test_invalid_local_date_does_not_change_database(self):
        before = self.snapshot()
        self.write('[fecha-invalida]\ntitulo = Prueba\nyoutube = https://youtu.be/abcdefghijk\nfecha = 31-02-2026\n')
        with self.assertRaisesRegex(ContentError, 'fecha inválida'):
            sync_preaching(self.root)
        self.assertEqual(self.snapshot(), before)
