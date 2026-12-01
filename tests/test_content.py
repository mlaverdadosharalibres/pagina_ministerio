"""Regresiones del generador: ejecutar python -m unittest discover -s tests -v."""

import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

import build
from site_builder.data import ContentError, load_data
from site_builder.verify import verify_site
from site_builder.migration import migrate

SOURCE = Path(__file__).resolve().parents[1]


class ContentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        for name in ("templates", "assets", "server"):
            shutil.copytree(SOURCE / name, self.root / name)
        shutil.copytree(SOURCE / 'tests/fixtures/legacy', self.root / 'data')

    def tearDown(self):
        self.temp.cleanup()

    def change(self, name, edit):
        file = self.root / "data" / f"{name}.json"
        value = json.loads(file.read_text(encoding="utf-8"))
        edit(value)
        file.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")

    def generate(self, url=None):
        # Cada reconstrucción aquí importa una fixture aislada, nunca la base real.
        assert self.root == Path(self.temp.name).resolve() and self.root != SOURCE
        (self.root / 'data/iglesia.db').unlink(missing_ok=True)
        if (self.root / 'content').exists():
            shutil.rmtree(self.root / 'content')
        migrate(self.root)
        for name in ('declaracion-fe.json', 'contacto-fe.json', 'preaching-feed.json'):
            shutil.copyfile(SOURCE / 'content' / name, self.root / 'content' / name)
        with patch.object(build, "ROOT", self.root), contextlib.redirect_stdout(io.StringIO()):
            return build.build(url)

    def test_initial_data_and_relative_links(self):
        self.assertEqual(self.generate(), 11)
        self.assertEqual(verify_site(self.root / "dist"), 11)
        html = (self.root / "dist/index.html").read_text(encoding="utf-8")
        self.assertIn("Evangelístico", html)
        self.assertIn("Hará", html)
        self.assertIn('href="assets/css/styles.css"', html)
        self.assertNotIn("C:\\", html)
        self.assertFalse((self.root / "dist/data").exists())

    def test_malformed_json_reports_file_and_line(self):
        (self.root / "data/predicaciones.json").write_text('[{"titulo": }]', encoding="utf-8")
        with self.assertRaisesRegex(ContentError, r"predicaciones.json.*línea 1"):
            load_data(self.root)

    def test_missing_file(self):
        (self.root / "data/paises.json").unlink()
        with self.assertRaisesRegex(ContentError, "paises.json.*falta"):
            load_data(self.root)

    def test_required_title(self):
        self.change("predicaciones", lambda rows: rows[0].pop("titulo"))
        with self.assertRaisesRegex(ContentError, "predicaciones.json.*titulo"):
            load_data(self.root)

    def test_empty_congregation_name(self):
        self.change("congregaciones", lambda rows: rows[0].update(nombre=" "))
        with self.assertRaisesRegex(ContentError, r"congregaciones.json\[0\].nombre"):
            load_data(self.root)

    def test_country_reference(self):
        self.change("congregaciones", lambda rows: rows[0].update(pais="no-existe"))
        with self.assertRaisesRegex(ContentError, "pais.*inexistente"):
            load_data(self.root)

    def test_congregation_reference(self):
        self.change("predicaciones", lambda rows: rows[0].update(congregacion="no-existe"))
        with self.assertRaisesRegex(ContentError, "congregacion.*inexistente"):
            load_data(self.root)

    def test_duplicate_ids(self):
        self.change("paises", lambda rows: rows.append(rows[0].copy()))
        with self.assertRaisesRegex(ContentError, "duplicados"):
            load_data(self.root)

    def test_wrong_field_type(self):
        self.change("congregaciones", lambda rows: rows[0].update(cultos="domingo"))
        with self.assertRaisesRegex(ContentError, "cultos.*lista"):
            load_data(self.root)

    def test_invalid_date(self):
        self.change("predicaciones", lambda rows: rows[0].update(fecha="2026-02-30"))
        with self.assertRaisesRegex(ContentError, "fecha.*inválida"):
            load_data(self.root)

    def test_missing_image(self):
        self.change("congregaciones", lambda rows: rows[0].update(foto="assets/images/no-existe.webp"))
        with self.assertRaisesRegex(ContentError, "foto.*inexistente"):
            load_data(self.root)

    def test_unsafe_paths_and_urls(self):
        for field, value in [("foto", "assets/../data/iglesia.json"),
                             ("mapa", "javascript:alert(1)"),
                             ("mapa", "//example.com"),
                             ("whatsapp", "[PENDIENTE]")]:
            with self.subTest(field=field, value=value):
                self.change("congregaciones", lambda rows: rows[0].update({field: value}))
                with self.assertRaises(ContentError):
                    load_data(self.root)
                self.change("congregaciones", lambda rows: rows[0].update({field: ""}))

    def test_html_is_escaped(self):
        self.change("actividades", lambda rows: rows[0].update(titulo='<script>alert("x")</script>'))
        self.generate()
        html = (self.root / "dist/actividades.html").read_text(encoding="utf-8")
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn('<script>alert("x")</script>', html)

    def test_deployment_in_repository_subpath(self):
        base = "https://usuario.github.io/nombre-repositorio/"
        self.change("configuracion", lambda data: data.update(publicado=True))
        self.generate(base)
        html = (self.root / "dist/index.html").read_text(encoding="utf-8")
        self.assertIn(f'rel="canonical" href="{base}index.html"', html)
        self.assertIn('content="index, follow"', html)
        urls = ET.parse(self.root / "dist/sitemap.xml").findall(".//{*}loc")
        self.assertEqual(len(urls), 11)
        self.assertTrue(all(node.text.startswith(base) for node in urls))

    def test_empty_lists_generate_valid_pages(self):
        for name in ("paises", "congregaciones", "pastores", "ministerios", "predicaciones", "actividades", "galeria"):
            self.change(name, lambda rows: rows.clear())
        self.assertEqual(self.generate(), 9)

    def test_optional_media_schedules_contacts_and_authorities(self):
        photo = "assets/images/iglesia/biblia.svg"
        self.change("congregaciones", lambda rows: rows[0].update(
            foto=photo, correo="prueba@example.org", telefono="+56912345678",
            whatsapp="+56912345678", mapa="https://maps.google.com/?q=ejemplo",
            redes=[{"nombre": "Red de prueba", "url": "https://example.org/"}],
            cultos=[{"nombre": "Culto de prueba", "dia": "Domingo", "hora": "10:00"}]))
        self.change("predicaciones", lambda rows: rows[0].update(
            audio="https://example.org/predicacion.mp3", youtube="https://youtu.be/ejemplo"))
        self.change("pastores", lambda rows: rows.append({"id": "pastor-prueba",
            "nombre": "Autoridad de prueba", "cargo": "Cargo de prueba",
            "descripcion": "Solo para pruebas", "foto": photo, "ejemplo": True}))
        self.change("galeria", lambda rows: rows.append({"id": "foto-prueba",
            "titulo": "Imagen de prueba", "foto": photo, "alt": "Biblia ilustrada",
            "descripcion": "Solo para pruebas", "congregacion": "congregacion-ejemplo-a", "ejemplo": True}))
        self.generate()
        html = (self.root / "dist/congregacion-congregacion-ejemplo-a.html").read_text(encoding="utf-8")
        self.assertIn("mailto:prueba@example.org", html)
        self.assertIn("https://wa.me/56912345678", html)
        self.assertIn("Domingo · 10:00", html)
        predicacion = (self.root / "dist/predicaciones.html").read_text(encoding="utf-8")
        self.assertNotIn('<audio', predicacion)
        self.assertNotIn("https://youtu.be/ejemplo", predicacion)
        self.assertIn("data-preaching-list", predicacion)
        self.assertIn('alt="Biblia ilustrada"', (self.root / "dist/galeria.html").read_text(encoding="utf-8"))

    def test_add_country_and_congregation_using_only_json(self):
        self.change("paises", lambda rows: rows.append({"id": "pais-prueba", "nombre": "[EJEMPLO] País de prueba", "ejemplo": True}))
        self.change("congregaciones", lambda rows: rows.append(dict(rows[0], id="nueva", pais="pais-prueba")))
        self.assertEqual(self.generate(), 12)
        self.assertTrue((self.root / "dist/congregacion-nueva.html").is_file())

    def test_failed_build_preserves_previous_dist(self):
        self.generate()
        old = (self.root / "dist/index.html").read_bytes()
        self.change("congregaciones", lambda rows: rows[0].update(nombre=""))
        with self.assertRaises(ContentError):
            self.generate()
        self.assertEqual(old, (self.root / "dist/index.html").read_bytes())

    def test_removed_congregation_leaves_no_stale_page(self):
        self.generate()
        self.change("congregaciones", lambda rows: rows.pop())
        self.generate()
        self.assertFalse((self.root / "dist/congregacion-congregacion-ejemplo-b.html").exists())

    def test_broken_links_are_detected(self):
        self.generate()
        file = self.root / "dist/index.html"
        file.write_text(file.read_text(encoding="utf-8").replace('href="nosotros.html"', 'href="no-existe.html"'), encoding="utf-8")
        with self.assertRaisesRegex(ContentError, "no-existe.html"):
            verify_site(self.root / "dist")


if __name__ == "__main__":
    unittest.main()
