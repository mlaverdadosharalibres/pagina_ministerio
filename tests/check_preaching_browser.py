import json
import threading
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
(root / '.checks').mkdir(exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(root / 'dist')))
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}'
try:
    with sync_playwright() as p:
        browser = p.chromium.launch(channel='msedge', headless=True)
        page = browser.new_page()
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        for width in [390, 1366]:
            page.set_viewport_size({'width': width, 'height': 900})
            for filename in ['index.html', 'predicaciones.html']:
                page.goto(f'{url}/{filename}')
                page.locator('[data-preaching-grid] article').nth(5).wait_for()
                assert page.locator('[data-preaching-grid] article').count() == 6
                assert page.locator('.preaching-summary').count() == 6
                assert all(page.locator('.preaching-summary').all_text_contents())
                assert page.locator('iframe').count() == 0
                first_id = page.locator('[data-preaching-grid] article').first.get_attribute('id').removeprefix('youtube-')
                page.locator('.preaching-play-button').first.click()
                assert page.locator('iframe').count() == 1
                assert first_id in page.locator('iframe').get_attribute('src')
                assert page.url == f'{url}/{filename}'
                assert page.locator('iframe').get_attribute('referrerpolicy') == 'strict-origin-when-cross-origin'
                page.locator('.preaching-play-button').first.click()
                assert page.locator('iframe').count() == 1
                assert first_id not in page.locator('iframe').get_attribute('src')
                assert page.locator('[data-preaching-grid] article').first.locator('button').count() == 1
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (filename, width)
                assert page.locator('.preaching-scripture').count() == 6
                assert page.locator('[data-featured-video]').count() == 0
                assert page.locator('.featured-message').count() == 0
                assert 'HUGO ALBORNOZ PREDICAS' not in page.locator('body').inner_text()
                if filename == 'predicaciones.html':
                    page.locator('[data-preaching-search]').fill('zzzz-no-existe')
                    assert page.locator('[data-preaching-grid] article:visible').count() == 0
                    title = page.locator('[data-preaching-grid] h2').first.inner_text()
                    page.locator('[data-preaching-search]').fill(title)
                    assert page.locator('[data-preaching-grid] article:visible').count() == 1
                    page.locator('[data-preaching-search]').fill('')
                    page.locator('[data-preaching-grid]').scroll_into_view_if_needed()
                    page.screenshot(path=str(root / f'.checks/preaching-list-{width}.png'))
        feed = json.loads((root / 'content/preaching-feed.json').read_text(encoding='utf-8'))
        feed['videos'][0]['title'] = '<img src=x onerror=alert(1)>'
        feed['videos'][0]['summary'] = '<script>alert(1)</script>'
        feed['videos'][0]['references'] = [{'reference': 'Juan 3:16', 'source': 'video', 'seconds': 75}]
        page.route('**/api/preaching-feed.json', lambda route: route.fulfill(json=feed))
        page.goto(f'{url}/predicaciones.html')
        page.locator('[data-preaching-grid] article').nth(5).wait_for()
        assert page.locator('[data-preaching-grid] h2').first.inner_text() == feed['videos'][0]['title']
        assert page.locator('[data-preaching-grid] h2 img').count() == 0
        assert page.locator('.preaching-summary').first.inner_text() == '<script>alert(1)</script>'
        assert page.locator('.preaching-summary script').count() == 0
        page.locator('.scripture-seek').first.click()
        assert page.locator('iframe').get_attribute('src').endswith('start=75')
        page.locator('.scripture-seek').first.click()
        assert page.locator('iframe').count() == 1
        # Compatibilidad con el JSON del hosting anterior a esta entrega.
        for video in feed['videos']:
            video.pop('summary', None)
        page.reload()
        page.locator('[data-preaching-grid] article').nth(5).wait_for()
        assert page.locator('.preaching-summary').first.inner_text().startswith('Tema del mensaje:')
        page.unroute('**/api/preaching-feed.json')
        page.route('**/api/preaching-feed.json', lambda route: route.fulfill(status=503, body='error'))
        page.goto(f'{url}/predicaciones.html')
        page.get_by_text('No pudimos cargar las predicaciones.', exact=False).wait_for()
        assert page.locator('[data-preaching-status]').is_visible()
        assert not errors, errors
        browser.close()
    print('OK: navegador móvil/escritorio, 6 videos, búsqueda, iframe por clic, XSS y fallback.')
finally:
    server.shutdown()
    server.server_close()
