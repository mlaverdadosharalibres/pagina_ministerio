"""Verifica diseño de congregaciones y vencimiento sin reconstruir el sitio."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
(ROOT / '.checks').mkdir(exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT / 'dist')))
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{server.server_port}'
try:
    with sync_playwright() as p:
        browser = p.chromium.launch(channel='msedge', headless=True)
        page = browser.new_page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        for width in [390, 1366]:
            page.set_viewport_size({'width': width, 'height': 900})
            for identifier in ['1', '2']:
                page.goto(base + f'/congregacion-{identifier}.html')
                page.locator('.encargados-portrait img').wait_for()
                page.locator('.encargados-portrait img').scroll_into_view_if_needed()
                page.wait_for_function("() => [...document.querySelectorAll('.encargados-portrait img,.congregation-cover img')].every(img => img.complete && img.naturalWidth > 0)")
                figure = page.locator('.encargados-portrait')
                assert figure.locator('figcaption .portrait-name').count() == 2
                image_box = figure.locator('img').bounding_box()
                caption_box = figure.locator('figcaption').bounding_box()
                assert image_box['height'] <= (280 if width < 600 else 320)
                assert figure.bounding_box()['width'] <= 300
                assert page.locator('.congregation-cover img').bounding_box()['height'] <= (200 if width < 600 else 280)
                assert page.locator('.country-flag-small').get_attribute('src').endswith('/ecuador.svg')
                assert caption_box['y'] >= image_box['y'] + image_box['height'] - 1
                assert page.locator('dl').filter(has_text='Encargado').count() == 0
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
                if identifier == '2':
                    assert 'Darwin José Asadovay Silva' in figure.inner_text()
                    assert 'Mery Maribel Arrieta Rea' in figure.inner_text()
                    assert 'Martes · 18:00' in page.locator('.schedule').inner_text()
                    assert 'Domingo · 10:00' in page.locator('.schedule').inner_text()
                    figure.screenshot(path=str(ROOT / f'.checks/calderon-encargados-{width}.png'))
                    page.screenshot(path=str(ROOT / f'.checks/calderon-pagina-{width}.png'), full_page=True)
            page.goto(base + '/congregaciones.html')
            for card in page.locator('.church-card').all():
                flag = card.locator('.country-flag-small')
                flag.scroll_into_view_if_needed()
                assert flag.count() == 1
                country = card.locator('.country-label').text_content().strip()
                assert flag.get_attribute('src').endswith('/' + {'Chile': 'chile', 'Ecuador': 'ecuador'}[country] + '.svg')
                assert flag.bounding_box()['width'] == 24
                assert flag.evaluate('(img) => img.complete && img.naturalWidth > 0')
                if card.locator('.card-photo').count():
                    assert card.locator('.card-photo').bounding_box()['height'] <= 200
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            page.screenshot(path=str(ROOT / f'.checks/directorio-{width}.png'), full_page=True)
        page.goto(base + '/actividades.html')
        assert page.locator('#aniversario-iglesia-central-2026').count() == 0
        # Agregar fechas controladas: verifica el paso de día en ambos países sin recompilar.
        page.evaluate("""() => {
          const list = document.createElement('div'); list.dataset.activityList = '';
          for (const zone of ['America/Santiago', 'America/Guayaquil']) {
            const item = document.createElement('article'); item.dataset.activityItem = '';
            item.dataset.expiresOn = '2026-12-01'; item.dataset.eventTimezone = zone; list.append(item);
          }
          const empty = document.createElement('p'); empty.dataset.activitiesEmpty = ''; empty.textContent = 'Sin actividades vigentes'; list.append(empty);
          list.id = 'test-dates'; document.body.append(list);
          refreshActivityDates(new Date('2026-12-02T03:30:00Z'));
        }""")
        assert page.locator('#test-dates article').nth(0).get_attribute('hidden') is not None
        assert page.locator('#test-dates article').nth(1).get_attribute('hidden') is None
        page.evaluate("refreshActivityDates(new Date('2026-12-02T05:00:00Z'))")
        assert page.locator('#test-dates [data-activities-empty]').is_visible()
        assert page.locator('#test-dates article:visible').count() == 0
        page.goto(base + '/index.html')
        assert 'Aniversario Iglesia Central' not in page.locator('body').inner_text()
        assert not errors, errors
        browser.close()
    print('OK: fotos, pies de foto, Calderón, móvil/escritorio y vencimiento por zona horaria.')
finally:
    server.shutdown(); server.server_close()
