"""Comprueba archivos, enlaces y fragmentos de todas las páginas generadas."""

import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from .data import ContentError


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.ids = set()
        self.h1 = 0
        self.errors = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            if attrs["id"] in self.ids:
                self.errors.append(f"id duplicado: {attrs['id']}")
            self.ids.add(attrs["id"])
        if tag == "h1":
            self.h1 += 1
        if tag == "img" and "alt" not in attrs:
            self.errors.append("imagen sin texto alternativo")
        for key in ("href", "src", "poster"):
            if key in attrs:
                self.links.append(attrs[key])


def verify_site(directory):
    directory = Path(directory).resolve()
    pages = {}
    errors = []
    for file in directory.glob("*.html"):
        text = file.read_text(encoding="utf-8")
        parser = PageParser()
        parser.feed(text)
        pages[file] = parser
        if parser.h1 != 1:
            errors.append(f"{file.name}: debe existir exactamente un H1.")
        if 'lang="es"' not in text or '<meta charset="utf-8">' not in text:
            errors.append(f"{file.name}: falta idioma o UTF-8.")
        errors.extend(f"{file.name}: {error}" for error in parser.errors)
    if not pages:
        errors.append("No se generaron páginas HTML.")
    refs = [(file, link) for file, parser in pages.items() for link in parser.links]
    for css in directory.glob("assets/css/*.css"):
        refs.extend((css, match.strip(' \"\'')) for match in re.findall(r"url\(([^)]+)\)", css.read_text(encoding="utf-8")))
    for file, link in refs:
        parts = urlsplit(link)
        if parts.scheme in {"https", "mailto", "tel"}:
            continue
        if parts.scheme or parts.netloc or link.startswith("/") or "\\" in link:
            errors.append(f"{file.name}: ruta no relativa o esquema inválido: {link}")
            continue
        target = (file.parent / unquote(parts.path)).resolve() if parts.path else file
        if not target.is_relative_to(directory) or not target.is_file():
            errors.append(f"{file.name}: archivo inexistente: {link}")
        elif parts.fragment and target in pages and unquote(parts.fragment) not in pages[target].ids:
            errors.append(f"{file.name}: ancla inexistente: {link}")
    if errors:
        raise ContentError("Verificación del sitio:\n- " + "\n- ".join(errors))
    return len(pages)
