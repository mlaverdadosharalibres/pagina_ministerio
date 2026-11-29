"""La vista previa anterior se conserva si Windows bloquea el reemplazo."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import build


class PublishTests(unittest.TestCase):
    def test_transient_lock_is_retried(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            output = root / '.build-test'
            output.mkdir()
            (output / 'index.html').write_text('nuevo')
            real_replace = Path.replace
            calls = []

            def replace(path, destination):
                if path == output:
                    calls.append(path)
                    if len(calls) < 3:
                        raise PermissionError('Bloqueo temporal')
                return real_replace(path, destination)

            with patch.object(build, 'ROOT', root), patch('build.time.sleep'), patch.object(Path, 'replace', replace):
                build.publish_generated(output)
            self.assertEqual((root / 'dist/index.html').read_text(), 'nuevo')
            self.assertEqual(len(calls), 3)

    def test_permanent_lock_restores_previous_site(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            output = root / '.build-test'
            output.mkdir()
            (output / 'index.html').write_text('nuevo')
            (root / 'dist').mkdir()
            (root / 'dist/index.html').write_text('anterior')
            real_replace = Path.replace

            def replace(path, destination):
                if path == output:
                    raise PermissionError('Bloqueo persistente')
                return real_replace(path, destination)

            with patch.object(build, 'ROOT', root), patch('build.time.sleep'), patch.object(Path, 'replace', replace):
                with self.assertRaises(PermissionError):
                    build.publish_generated(output)
            self.assertEqual((root / 'dist/index.html').read_text(), 'anterior')
