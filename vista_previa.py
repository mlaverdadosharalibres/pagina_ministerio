"""Genera la pagina y la abre como archivo local, sin publicarla."""

import argparse
import sys
import webbrowser

from build import ROOT, build
from jinja2 import TemplateError
from site_builder.data import ContentError


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sin-abrir", action="store_true", help="Solo generar y verificar.")
    args = parser.parse_args()
    try:
        build()
    except (ContentError, TemplateError, OSError) as exc:
        print(f"No se pudo generar la vista previa: {exc}", file=sys.stderr)
        return 1
    page = (ROOT / "dist" / "index.html").as_uri()
    print(f"Vista previa local: {page}")
    if not args.sin_abrir and not webbrowser.open(page):
        print("Abra dist/index.html en su navegador.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
