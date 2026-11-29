"""Markdown editorial sin HTML ejecutable, con enlaces y recursos verificados."""

from html import escape
from html.parser import HTMLParser
from urllib.parse import urlsplit

import markdown
from markupsafe import Markup

from .data import ContentError, https_url, local_asset, validate_string


class SafeMarkdown(HTMLParser):
    TAGS = {'p','h1','h2','h3','h4','h5','h6','ul','ol','li','strong','em','blockquote','pre','code','hr','br','a','img'}

    def __init__(self, root):
        super().__init__(convert_charrefs=True)
        self.root = root
        self.parts = []

    def tag_name(self, tag):
        # El contenido está dentro de secciones H2 o puntos de fe H3.
        return 'h' + str(min(6, int(tag[1]) + 2)) if tag.startswith('h') and len(tag) == 2 and tag[1].isdigit() else tag

    def handle_starttag(self, tag, attrs):
        if tag not in self.TAGS:
            raise ContentError(f'Elemento Markdown no admitido: {tag}')
        attributes = dict(attrs)
        cleaned = []
        for name, value in attributes.items():
            if name not in {'href','src','title','alt'}:
                continue
            if name in {'href','src'}:
                value = value or ''
                parsed = urlsplit(value)
                if name == 'src':
                    local_asset(value, self.root, 'Markdown: imagen')
                elif parsed.scheme == 'https':
                    https_url(value, 'Markdown: enlace')
                elif parsed.scheme == 'mailto':
                    validate_string('correo', value[7:], 'Markdown: correo', self.root)
                elif parsed.scheme or parsed.netloc or value.startswith('/') or '\\' in value:
                    raise ContentError(f'Enlace Markdown no permitido: {value}')
            cleaned.append(f' {name}="{escape(value or "", quote=True)}"')
        self.parts.append('<' + self.tag_name(tag) + ''.join(cleaned) + '>')

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        self.parts.append('</' + self.tag_name(tag) + '>')

    def handle_data(self, data):
        self.parts.append(escape(data, quote=False))


def render_markdown(text, root):
    parser = SafeMarkdown(root)
    # Escapar antes de procesar impide insertar HTML crudo desde los .md.
    parser.feed(markdown.markdown(escape(text, quote=False)))
    parser.close()
    return Markup(''.join(parser.parts))
