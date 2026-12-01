"""Genera el sitio y lo sirve en localhost, sin publicarlo en Internet."""

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import sys
from urllib.parse import unquote, urlsplit
import webbrowser

from build import ROOT, build
from jinja2 import TemplateError
from site_builder.data import ContentError


class PreviewHandler(SimpleHTTPRequestHandler):
    def send_head(self):
        path = unquote(urlsplit(self.path).path)
        if any(part.startswith('.') for part in path.split('/') if part) or path.lower().endswith('.php'):
            self.send_error(404)
            return None
        return super().send_head()

    def list_directory(self, path):
        self.send_error(404)
        return None

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sin-abrir', action='store_true', help='Solo generar y verificar.')
    args = parser.parse_args()
    try:
        build()
        if args.sin_abrir:
            return 0
        handler = partial(PreviewHandler, directory=str(ROOT / 'dist'))
        with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
            page = f'http://127.0.0.1:{server.server_port}/index.html'
            print(f'Vista previa local: {page}', flush=True)
            print('Mantenga esta ventana abierta. Pulse Ctrl+C para detener la vista previa.', flush=True)
            if not webbrowser.open(page):
                print(f'Abra {page} en su navegador.', flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        print('Vista previa detenida.')
    except (ContentError, TemplateError, OSError) as exc:
        print(f'No se pudo generar o iniciar la vista previa: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
