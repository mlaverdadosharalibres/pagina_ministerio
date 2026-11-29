"""Contrasta la fuente publicada con el anexo y, opcionalmente, el PDF v1.3.

python scripts/verificar_declaracion.py ANEXO.md --pdf ORIGINAL.pdf
Solo para la comprobación PDF: pip install pypdf cryptography.
"""
import argparse
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def normalize(text):
    return ' '.join(text.split())


def parse(text):
    parts = re.split(r'Artículo (\d+)\. ([^\n]+)\n', text)
    intro = parts[0].split('LIBRES', 1)[1].strip()
    articles = []
    for i in range(1, len(parts), 3):
        body = parts[i + 2].split('Compromiso doctrinal')[0]
        articles.append((int(parts[i]), normalize(parts[i + 1]), normalize(body)))
    tail = text.split('Compromiso doctrinal')[1]
    commitment, reference = tail.split('Referencias bíblicas', 1)
    return normalize(intro), articles, normalize(commitment), normalize('Referencias bíblicas' + reference)


def verify(markdown, pdf=None):
    instructions = Path(markdown).read_text(encoding='utf-8')
    annex = instructions.split('```text')[1].split('```')[0].strip()
    expected = parse(annex)
    data = json.loads((ROOT / 'content/declaracion-fe.json').read_text(encoding='utf-8'))
    actual = (data['intro'], [(a['number'], a['title'], normalize(' '.join(a['paragraphs']))) for a in data['articles']], data['commitment'], data['reference'])
    assert expected == actual, 'El contenido no coincide con el anexo.'
    assert [a['number'] for a in data['articles']] == list(range(1, 25))
    published = ROOT / 'dist/nosotros.html'
    if published.exists():
        cards = re.findall(r'<article class="purpose-card">(.*?)</article>', published.read_text(encoding='utf-8'), re.S)
        assert len(cards) == 2
        for title, card in zip(['Nuestra misión', 'Nuestra visión'], cards):
            approved = instructions.split('##### ' + title + '\n\n')[1].split('\n\n')[:2]
            rendered = normalize(html.unescape(re.sub(r'<[^>]+>', ' ', card)))
            assert rendered == normalize(title + ' ' + ' '.join(approved)), f'Texto de {title} diferente del aprobado.'
    if pdf:
        from pypdf import PdfReader
        reader = PdfReader(pdf)
        assert len(reader.pages) == 9
        text = '\n'.join(p.extract_text(extraction_mode='layout') for p in reader.pages)
        text, count = re.subn(r'Declaración de fe \| Versión 1\.3[^\n]*Página \d+ de 9', '', text)
        assert count == 9
        assert parse(text) == expected, 'El PDF no coincide con el anexo.'
    print('OK: 24 números, títulos, cuerpos, referencias, introducción y compromiso' + (' contrastados con los 9 folios del PDF v1.3.' if pdf else '.'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('markdown')
    parser.add_argument('--pdf')
    args = parser.parse_args()
    verify(args.markdown, args.pdf)
