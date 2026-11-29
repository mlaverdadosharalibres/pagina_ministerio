"""Comprueba metadatos, contraste de texto renderizado y variantes del logo."""
import json
import sqlite3
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.checks'
with sqlite3.connect(ROOT / 'data/iglesia.db') as connection:
    institution = connection.execute('SELECT nombre FROM iglesia WHERE id=1').fetchone()[0]
with sync_playwright() as p:
    browser = p.chromium.launch(channel='chrome', headless=True)
    page = browser.new_page(viewport={'width': 1366, 'height': 900})
    failures, pairs = [], {}
    pages = sorted((ROOT / 'dist').glob('*.html'))
    for file in pages:
        page.goto(file.as_uri())
        assert page.locator('nav a', has_text='Vida congregacional').count() == 1
        assert page.locator('link[rel="icon"]').count() == 4
        assert page.locator('link[rel="apple-touch-icon"]').count() == 1
        assert page.locator('.brand img').get_attribute('src').endswith('logo-transparente.png')
        assert institution in page.title()
        if file.name == 'index.html':
            assert page.title() == institution
        checks = page.evaluate('''() => {
          const rgb = s => (s.match(/[\\d.]+/g) || []).map(Number);
          const lum = c => c.slice(0,3).map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((a,v,i)=>a+v*[.2126,.7152,.0722][i],0);
          const result = [];
          for(const el of document.querySelectorAll('body *')) {
            if(![...el.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()) || !el.getClientRects().length) continue;
            const s=getComputedStyle(el); if(s.visibility==='hidden') continue;
            let bg=[255,255,255];
            for(let parent=el;parent;parent=parent.parentElement) {
              const candidate=rgb(getComputedStyle(parent).backgroundColor);
              if(candidate.length===3||candidate[3]===1){bg=candidate;break;}
            }
            const fg=rgb(s.color), l1=lum(fg),l2=lum(bg);
            const ratio=(Math.max(l1,l2)+.05)/(Math.min(l1,l2)+.05);
            const large=parseFloat(s.fontSize)>=24 || (parseFloat(s.fontSize)>=18.66 && parseInt(s.fontWeight)>=700);
            result.push({text:el.textContent.trim().slice(0,80),foreground:s.color,background:bg,ratio,minimum:large?3:4.5});
          }
          return result;
        }''')
        for check in checks:
            pairs[check['foreground'] + '/' + str(check['background'])] = round(check['ratio'], 2)
            if check['ratio'] + .001 < check['minimum']:
                failures.append(dict(check, page=file.name))
        if file.name in ('ministerios.html', 'nosotros.html', 'contacto.html'):
            page.screenshot(path=str(OUT / f'identidad-{file.stem}.png'), full_page=True)

    logo = (ROOT / 'assets/images/identidad/logo-transparente.png').as_uri()
    favicon = (ROOT / 'assets/icons/favicon.svg').as_uri()
    page.goto((ROOT / 'dist/index.html').as_uri())
    page.set_content(f'''<style>body{{margin:0;font:16px Arial;background:#fdfcf9}}main{{display:flex}}section{{width:33.333%;padding:24px;box-sizing:border-box}}img{{width:100%;height:auto}}h2{{font-size:18px}}.icons img{{width:32px}}.icons .small{{width:16px}}</style>
      <main><section style="background:#fdfcf9;color:#29324a"><h2>Fondo claro</h2><img src="{logo}"></section>
      <section style="background:#2f3b6b;color:white"><h2>Fondo oscuro</h2><img src="{logo}"></section>
      <section style="background:#edf0f8;color:#29324a"><h2>Fondo pastel</h2><img src="{logo}"></section></main>
      <section class="icons"><h2>Favicon 16 y 32 px</h2><img class="small" src="{favicon}"><img src="{favicon}"></section>''')
    page.locator('img').evaluate_all('imgs => Promise.all(imgs.map(i=>i.decode()))')
    page.screenshot(path=str(OUT / 'logo-fondos-favicon.png'), full_page=True)
    browser.close()
report = {'pages': len(pages), 'text_contrast_pairs': pairs, 'failures': failures,
          'scope': 'Textos visibles estáticos, fondos sólidos; no evalúa texto incorporado en el emblema.'}
(OUT / 'identidad.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(report, ensure_ascii=False, indent=2))
assert not failures, 'Hay textos con contraste insuficiente.'
