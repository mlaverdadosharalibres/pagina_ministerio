"""Pruebas reales de diseño y navegación. Requiere requirements-checks.txt y Chrome/Edge."""

import argparse
import json
import sqlite3
import threading
import unicodedata
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
WIDTHS = (320, 360, 390, 768, 900, 1024, 1366, 1920)


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        prefix = "/nombre-repositorio/"
        if not self.path.startswith(prefix):
            self.send_error(404)
            return
        self.path = "/" + self.path[len(prefix):]
        super().do_GET()


def check(channel):
    with sqlite3.connect(ROOT / 'data/iglesia.db') as conn:
        institution = conn.execute('SELECT nombre FROM iglesia WHERE id=1').fetchone()[0]
    pages = sorted((ROOT / "dist").glob("*.html"))
    assert len(pages) >= 8, f"Falta generar el sitio en {ROOT / 'dist'}. Ejecute python build.py."
    # Solo dist se sirve: las fuentes y JSON nunca quedan expuestos por este servidor.
    handler = partial(QuietHandler, directory=str(ROOT / "dist"))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}/nombre-repositorio"
    output = ROOT / ".checks"
    output.mkdir(exist_ok=True)
    errors = []
    visited = 0
    try:
        with sync_playwright() as playwright:
            if channel in ("firefox", "webkit"):
                browser = getattr(playwright, channel).launch(headless=True)
            else:
                browser = playwright.chromium.launch(channel=channel, headless=True)
            page = browser.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("response", lambda response: errors.append(f"HTTP {response.status}: {response.url}") if response.status >= 400 else None)
            for width in WIDTHS:
                page.set_viewport_size({"width": width, "height": 900})
                for file in pages:
                    page.goto(f"{base}/{file.name}")
                    page.wait_for_load_state("networkidle")
                    assert page.locator("h1").count() == 1, file.name
                    overflow = page.evaluate("document.documentElement.scrollWidth > innerWidth")
                    assert not overflow, f"Desbordamiento horizontal: {file.name} a {width}px"
                    assert page.locator("body").evaluate("el => getComputedStyle(el).fontFamily.includes('Segoe')"), "No cargó CSS"
                    # También comprobar las imágenes diferidas situadas bajo el pliegue.
                    page.locator("img").evaluate_all("async imgs => { for (const img of imgs) img.loading = 'eager'; await Promise.all(imgs.map(img => img.decode())); }")
                    assert page.locator("img").evaluate_all("imgs => imgs.every(img => img.complete && img.naturalWidth > 0)"), file.name
                    if width < 900:
                        button = page.get_by_role("button", name="Menú")
                        assert not page.locator("#navegacion").is_visible()
                        button.click()
                        assert page.get_by_role("navigation", name="Navegación principal").is_visible()
                        assert button.get_attribute("aria-expanded") == "true"
                        page.locator("#navegacion a").first.focus()
                        page.keyboard.press("Escape")
                        assert not page.locator("#navegacion").is_visible()
                    visited += 1
                page.goto(f"{base}/index.html")
                if width in (390, 1366):
                    page.screenshot(path=str(output / f"inicio-{channel}-{width}.png"), full_page=True)
            page.goto(f"{base}/congregaciones.html", wait_until="networkidle")
            if not page.locator("#pais").count():
                (output / f"diagnostico-{channel}.html").write_text(page.content(), encoding="utf-8")
                raise AssertionError(f"No aparece el directorio; URL: {page.url}; errores: {errors}")
            cards = page.locator('[data-filter-item]')
            total_churches = cards.count()
            first_country = cards.first.get_attribute('data-country')
            first_name = cards.first.locator('h2').inner_text()
            expected_country_count = cards.evaluate_all('(items, country) => items.filter(item => item.dataset.country === country).length', first_country)
            page.select_option("#pais", first_country)
            assert page.locator("[data-filter-item]:visible").count() == expected_country_count
            page.fill("#buscar", "sin coincidencia")
            assert page.locator("[data-no-results]").is_visible()
            page.select_option("#pais", "")
            page.fill("#buscar", first_name)
            assert page.locator("[data-filter-item]:visible").count() >= 1
            assert first_name in page.locator("[data-filter-item]:visible").first.inner_text()
            page.fill("#buscar", "")
            assert page.locator("[data-filter-item]:visible").count() == total_churches
            page.goto(f"{base}/predicaciones.html", wait_until="networkidle")
            page.fill("#buscar-predicacion", "sin coincidencia")
            assert page.locator("[data-no-results]").is_visible()
            page.fill("#buscar-predicacion", "predicacion")
            titles = page.locator('[data-filter-item]').evaluate_all('items => items.map(el => el.dataset.searchText)')
            expected = sum('predicacion' in ''.join(c for c in unicodedata.normalize('NFD', title.lower()) if not unicodedata.combining(c)) for title in titles)
            assert page.locator("[data-filter-item]:visible").count() == expected
            assert page.locator("#categoria").count() == 0
            page.fill("#buscar-predicacion", "No indicado")
            assert page.locator("[data-no-results]").is_visible()
            page.fill("#buscar-predicacion", "")
            page.goto(f"{base}/index.html", wait_until="networkidle")
            if channel == "webkit":
                # WebKit de pruebas en Windows no recorre enlaces con Tab sintético.
                # Verificamos aquí foco + activación; el recorrido Tab se prueba
                # de forma completa en Chrome, Edge y Firefox.
                page.locator(".skip-link").focus()
            else:
                page.keyboard.press("Tab")
            assert page.locator(".skip-link").evaluate("el => el === document.activeElement")
            page.keyboard.press("Enter")
            assert page.evaluate("document.activeElement.id") == "contenido"
            # Apertura directa sin servidor y contenido accesible sin JavaScript.
            page.goto((ROOT / "dist/index.html").as_uri())
            assert institution == page.locator("h1").inner_text()
            assert page.title() == institution
            offline = browser.new_context(java_script_enabled=False, viewport={"width": 360, "height": 800})
            plain = offline.new_page()
            plain.goto(f"{base}/congregaciones.html")
            assert plain.locator("#navegacion").is_visible()
            assert plain.locator(".church-card:visible").count() == total_churches
            offline.close()
            browser.close()
        assert not errors, "\n".join(errors)
        report = {"navegador": channel, "anchos": WIDTHS, "paginas_verificadas": visited,
                  "errores_js_o_http": errors, "filtros_menu_sin_js_archivo_local": "OK",
                  "salto_teclado": "foco programático + Enter (limitación de WebKit Windows)" if channel == "webkit" else "Tab + Enter"}
        (output / f"navegador-{channel}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel", default="chrome", choices=("chrome", "msedge", "firefox", "webkit"))
    check(parser.parse_args().channel)
