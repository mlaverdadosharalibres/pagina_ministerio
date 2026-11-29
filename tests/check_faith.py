"""Pruebas de navegador para declaración y contacto; no envía correos reales."""
import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check():
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=str(ROOT / 'dist')))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{server.server_port}'
    payloads, errors = [], []
    doctrine = json.loads((ROOT / 'content/declaracion-fe.json').read_text(encoding='utf-8'))
    mode = {'value': 'failure'}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel='chrome', headless=True)
            page = browser.new_page()
            page.on('pageerror', lambda error: errors.append(str(error)))
            for width, columns in [(320, 1), (390, 1), (768, 2), (900, 2), (1366, 3), (1920, 3)]:
                page.set_viewport_size({'width': width, 'height': 900})
                page.goto(base + '/nosotros.html')
                assert page.locator('.local-nav a').first.inner_text() == 'Nuestra historia'
                assert page.locator('.prose > section').first.get_attribute('id') == 'historia'
                for link in page.locator('.local-nav a').all():
                    target = link.get_attribute('href')
                    link.click()
                    assert page.url.endswith(target)
                    assert page.locator(target).is_visible()
                assert page.locator('.purpose-card').count() == 2
                boxes = [card.bounding_box() for card in page.locator('.purpose-card').all()]
                assert (boxes[0]['y'] == boxes[1]['y']) == (width >= 640)
                if width in (390, 1366):
                    page.locator('#mision').screenshot(path=str(ROOT / f'.checks/nosotros-proposito-{width}.png'))
                page.locator('#fe .button').click()
                assert page.url.endswith('/declaracion-de-fe.html')
                if width < 900:
                    page.locator('.menu-toggle').click()
                nav = page.locator('#navegacion a').all_text_contents()
                assert nav[nav.index('Nosotros') + 1] == 'Declaración de fe'
                assert page.locator('#navegacion [aria-current]').inner_text() == 'Declaración de fe'
                if width < 900:
                    page.locator('#navegacion [aria-current]').focus()
                    page.keyboard.press('Escape')
                assert len(page.locator('.faith-grid').evaluate('el => getComputedStyle(el).gridTemplateColumns').split()) == columns
                assert page.locator('.faith-card > h2 .faith-icon').evaluate_all('els => els.map(el => el.dataset.icon)') == [c['icon'] for c in doctrine['categories']]
                assert page.locator('.faith-heading > p').last.inner_text() == doctrine['intro']
                assert page.locator('.faith-commitment > p').first.inner_text() == doctrine['commitment']
                assert page.locator('.article-body:visible').count() == 0
                assert not page.locator('#faith-form-panel').is_visible()
                for n in range(1, 25):
                    button = page.locator(f'#article-button-{n}')
                    button.click()
                    assert button.get_attribute('aria-expanded') == 'true'
                    assert page.locator('.article-body:visible').count() == 1
                    assert page.locator(f'#article-{n} p').count() == 2
                    assert page.locator(f'#article-{n} p').all_text_contents() == doctrine['articles'][n-1]['paragraphs']
                    assert button.locator('span').nth(1).inner_text() == doctrine['articles'][n-1]['title']
                    assert not page.evaluate('document.documentElement.scrollWidth > innerWidth')
                page.locator('#article-button-24').click()
                assert page.locator('.article-body:visible').count() == 0
                page.locator('#article-button-1').focus()
                page.keyboard.press('Enter')
                assert page.locator('#article-1').is_visible()
                page.locator('#article-1 .article-close').click()
                assert page.evaluate('document.activeElement.id') == 'article-button-1'
                page.screenshot(path=str(ROOT / f'.checks/declaracion-{width}.png'), full_page=True)
            def endpoint(route):
                if route.request.method == 'GET':
                    route.fulfill(status=200, json={'available': True, 'token': 'test-token'})
                else:
                    payloads.append(route.request.post_data_json)
                    if mode['value'] == 'failure':
                        route.fulfill(status=502, json={'message': 'Error de correo de prueba.'})
                    else:
                        route.fulfill(status=200, json={'accepted': True})
            page.route('**/api/contact.php', endpoint)
            page.set_viewport_size({'width': 390, 'height': 844})
            page.locator('#open-faith-form').click()
            page.locator('#faith-submit').click()
            assert page.locator('#error-name').inner_text()
            assert page.locator('#error-email').inner_text()
            assert page.locator('#error-reasons').inner_text()
            assert page.locator('#error-consent').inner_text()
            assert not payloads
            page.fill('#faith-name', 'Prueba local')
            page.fill('#faith-email', 'invalido')
            page.locator('[name="reasons"][value="2"]').check()
            assert page.locator('#faith-article-select').is_visible()
            assert page.locator('[name="articles"]').count() == 24
            page.locator('[name="articles"][value="1"]').check()
            page.locator('[name="articles"][value="24"]').check()
            page.locator('[name="articles"][value="1"]').uncheck()
            page.locator('[name="preference"][value="1"]').check()
            page.locator('[name="consent"]').check()
            page.locator('#faith-submit').click()
            assert page.locator('#error-email').inner_text()
            assert 'WhatsApp' in page.locator('#error-phone').inner_text()
            assert not payloads
            page.fill('#faith-email', 'prueba@example.test')
            page.fill('#faith-phone', '+56 9 1234 5678')
            page.locator('#close-faith-form').click()
            page.locator('#open-faith-form').click()
            assert page.input_value('#faith-name') == 'Prueba local'
            page.locator('#faith-contact-form').evaluate('form => { form.requestSubmit(); form.requestSubmit(); }')
            page.wait_for_function("document.querySelector('#faith-submit-error').textContent.includes('Error de correo')")
            assert len(payloads) == 1, 'Un doble envío inmediato debe producir una sola petición.'
            assert payloads[-1]['comments'] == ''
            assert payloads[-1]['articles'] == [24]
            assert page.input_value('#faith-email') == 'prueba@example.test'
            assert not page.locator('#faith-success').is_visible()
            page.locator('[name="reasons"][value="2"]').uncheck()
            page.locator('[name="reasons"][value="6"]').check()
            page.locator('[name="preference"][value="2"]').check()
            page.fill('#faith-phone', '')
            assert not page.locator('#faith-article-select').is_visible()
            assert not page.evaluate('document.documentElement.scrollWidth > innerWidth')
            mode['value'] = 'success'
            page.locator('#faith-submit').click()
            page.locator('#faith-success').wait_for(state='visible')
            assert payloads[-1]['articles'] == []
            assert payloads[-1]['phone'] == ''
            assert payloads[-1]['comments'] == ''
            page.locator('#faith-return').click()
            assert not page.locator('#faith-form-panel').is_visible()
            assert page.input_value('#faith-name') == ''
            assert page.evaluate('document.activeElement.id') == 'contacto-declaracion'
            # Alojamiento estático: un archivo PHP servido como texto nunca confirma éxito.
            page.unroute('**/api/contact.php', endpoint)
            page.locator('#open-faith-form').click()
            page.wait_for_function("document.querySelector('#faith-availability').textContent.includes('indisponible')")
            browser.close()
            assert not errors, errors
        print('OK: 6 tamaños, navegación/anclas, 24 artículos exclusivos, teclado, formulario, validaciones, conservación, errores y éxito simulado; sin correos reales.')
    finally:
        server.shutdown()
        server.server_close()


if __name__ == '__main__':
    check()
