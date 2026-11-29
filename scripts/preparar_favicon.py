"""Rasteriza el SVG local con Playwright (herramienta de desarrollo existente)."""
import base64
import struct
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
icons = ROOT / 'assets/icons'
with sync_playwright() as p:
    browser = p.chromium.launch(channel='chrome', headless=True)
    page = browser.new_page()
    svg = 'data:image/svg+xml;base64,' + base64.b64encode((icons / 'favicon.svg').read_bytes()).decode()
    for size, name in ((16, 'favicon-16x16.png'), (32, 'favicon-32x32.png'), (180, 'apple-touch-icon.png')):
        data = page.evaluate('''async ({svg, size}) => {
            const img = new Image(); img.src = svg; await img.decode();
            const c = document.createElement('canvas'); c.width = c.height = size;
            c.getContext('2d').drawImage(img, 0, 0, size, size);
            return c.toDataURL('image/png').split(',')[1];
        }''', {'svg': svg, 'size': size})
        (icons / name).write_bytes(base64.b64decode(data))
    browser.close()
images = [(size, (icons / f'favicon-{size}x{size}.png').read_bytes()) for size in (16, 32)]
header = struct.pack('<HHH', 0, 1, len(images))
offset = 6 + 16 * len(images)
entries = b''
for size, data in images:
    entries += struct.pack('<BBBBHHII', size, size, 0, 0, 1, 32, len(data), offset)
    offset += len(data)
(icons / 'favicon.ico').write_bytes(header + entries + b''.join(data for _, data in images))
print('SVG, ICO (16 y 32), PNG 16/32 y Apple 180 preparados.')
