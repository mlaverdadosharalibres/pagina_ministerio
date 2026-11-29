import json
from pathlib import Path
import tempfile
import unittest

from site_builder.data import ContentError
from site_builder.encargados import load_encargados


class EncargadosTests(unittest.TestCase):
    def test_optional_and_independent_by_congregation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(load_encargados(root), {})
            (root / 'content').mkdir()
            (root / 'assets').mkdir()
            (root / 'assets/foto.jpg').write_bytes(b'fixture')
            values = {'1': {'esposa': 'Nombre de ejemplo', 'foto': 'assets/foto.jpg'}, 'otra': {'esposa': '', 'foto': ''}}
            (root / 'content/encargados.json').write_text(json.dumps(values), encoding='utf-8')
            self.assertEqual(load_encargados(root), values)

    def test_missing_and_unsafe_photo_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'content').mkdir()
            for photo in ['assets/no-existe.jpg', '../foto.jpg', 'https://example.test/foto.jpg']:
                (root / 'content/encargados.json').write_text(json.dumps({'1': {'esposa': '', 'foto': photo}}), encoding='utf-8')
                with self.assertRaises(ContentError):
                    load_encargados(root)
