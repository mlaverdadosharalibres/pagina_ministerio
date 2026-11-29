"""Regresiones de contenido opcional y conservación de rutas."""
import tempfile
import unittest
from pathlib import Path

from site_builder.congregational_life import load_sections
from site_builder.content import render_markdown
from site_builder.data import ContentError


class CongregationalLifeTests(unittest.TestCase):
    def test_absent_and_empty_sections_are_not_published(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / 'content/vida-congregacional/servicio'
            folder.mkdir(parents=True)
            (folder / 'galeria.md').write_text('  \n', encoding='utf-8')
            self.assertEqual(load_sections(root, [{'id': 'servicio'}]), {'servicio': {}})

    def test_sections_belong_only_to_visible_catalog_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / 'content/vida-congregacional/servicio'
            folder.mkdir(parents=True)
            (folder / 'historial.md').write_text('## Registro autorizado\n\nRelato conservado.', encoding='utf-8')
            sections = load_sections(root, [{'id': 'servicio'}])
            self.assertIn('Relato conservado.', sections['servicio']['historial'])
            self.assertEqual(load_sections(root, []), {})
            self.assertIn('<h4>', render_markdown(sections['servicio']['historial'], root))

    def test_gallery_keeps_local_images_and_rejects_external_images(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'assets').mkdir()
            (root / 'assets/foto.png').write_bytes(b'fixture')
            self.assertIn('alt="Descripción"', render_markdown('![Descripción](assets/foto.png)', root))
            with self.assertRaises(ContentError):
                render_markdown('![Descripción](https://example.com/foto.png)', root)

    def test_optional_content_cannot_escape_content_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'outside').mkdir()
            (root / 'outside/informacion.md').write_text('No publicar', encoding='utf-8')
            (root / 'content/vida-congregacional').mkdir(parents=True)
            with self.assertRaises(ContentError):
                load_sections(root, [{'id': '../../outside'}])
