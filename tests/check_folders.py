"""Comprueba carpetas, filtros y enlaces directos en un navegador real."""
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright, expect


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check():
    root = Path(__file__).resolve().parents[1]
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=str(root / 'dist')))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{server.server_port}'
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel='msedge', headless=True)
            page = browser.new_page(viewport={'width': 390, 'height': 844})
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            for filename, prefix, deep in (
                ('actividades.html', 'agenda', 'oracion-sabados'),
                ('ministerios.html', 'vida', 'misericordia-hospitales'),
            ):
                page.goto(f'{base}/{filename}')
                directory = page.locator('[data-folder-directory]')
                panels = page.locator('[data-folder-panel]:visible')
                expect(directory).to_be_visible()
                expect(panels).to_have_count(0)
                page.locator('[data-search]').fill('no-match-123')
                expect(page.locator('[data-no-results]')).to_be_visible()
                page.locator('[data-search]').fill('Santiago')
                expect(page.locator('[data-folder-link]:visible')).to_have_count(1)
                page.locator('[data-folder-link]:visible').click()
                expect(directory).to_be_hidden()
                expect(panels).to_have_count(1)
                expect(page.locator(f'#{prefix}-santiago-chile')).to_be_visible()
                page.locator('[data-folder-back]:visible a').click()
                expect(directory).to_be_visible()
                expect(page.locator('[data-search]')).to_have_value('Santiago')
                page.go_back()
                expect(panels).to_have_count(1)
                page.go_forward()
                expect(directory).to_be_visible()
                page.locator('[data-search]').fill('')
                page.locator('[data-filter]').select_option(label='Ecuador')
                expect(page.locator('[data-folder-link]:visible')).to_have_count(1)
                page.locator('[data-folder-link]:visible').click()
                expect(page.locator(f'#{prefix}-ecuador')).to_be_visible()
                page.goto(f'{base}/{filename}#{deep}')
                expect(page.locator(f'#{deep}')).to_be_visible()
                expect(panels).to_have_count(1)
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                nojs = browser.new_context(java_script_enabled=False)
                fallback = nojs.new_page()
                fallback.goto(f'{base}/{filename}')
                expect(fallback.locator(f'#{deep}')).to_be_visible()
                nojs.close()
            assert not errors, errors
            browser.close()
            print('OK: folders, search, country, back/forward, deep links, mobile and no-JS.')
    finally:
        server.shutdown()
        server.server_close()


if __name__ == '__main__':
    check()
