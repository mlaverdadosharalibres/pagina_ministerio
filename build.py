"""Ejecutar: python build.py. Solo dist/ se publica."""

import argparse
import json
import os
import shutil
import sys
import time
from uuid import uuid4
from datetime import date
from pathlib import Path
from xml.etree import ElementTree as ET

from jinja2 import Environment, FileSystemLoader, StrictUndefined, TemplateError, select_autoescape

from site_builder.data import ContentError, https_url
from site_builder.database import load_data
from site_builder.links import sync_links, load_principal_pastor
from site_builder.content import render_markdown
from site_builder.congregational_life import load_sections
from site_builder.encargados import load_encargados
from site_builder.weekly import load_weekly
from site_builder.activity_dates import current_activities
from site_builder.preaching import sync_preaching, add_previews
from site_builder.verify import verify_site

ROOT = Path(__file__).resolve().parent
SECURITY_POLICY = (
    "default-src 'none'; script-src 'self'; style-src 'self'; "
    "img-src 'self' https://i.ytimg.com; font-src 'self'; media-src 'self'; "
    "connect-src 'self'; frame-src https://www.youtube-nocookie.com; object-src 'none'; "
    "base-uri 'none'; form-action 'none'"
)
PAGES = [
    ("index", "Inicio", "Un espacio para conocer nuestro ministerio y su vida congregacional."),
    ("nosotros", "Nosotros", "Nuestra identidad, historia, misión, visión y declaración de fe."),
    ("declaracion-de-fe", "Declaración de fe", "Nuestra declaración de fe y sus fundamentos bíblicos. Versión 1.3."),
    ("congregaciones", "Congregaciones", "Encuentre nuestras congregaciones por país, región y ciudad."),
    ("ministerios", "Vida congregacional", "Labores, servicios y reuniones que acompañan nuestra vida en comunidad."),
    ("predicaciones", "Predicaciones", "Predicaciones, textos bíblicos y mensajes del ministerio."),
    ("actividades", "Actividades", "Agenda de encuentros y actividades de nuestras congregaciones."),
    ("galeria", "Galería", "Fotografías y recuerdos de la vida de nuestras congregaciones."),
    ("contacto", "Contacto", "Información de contacto y medios oficiales del ministerio."),
]


def fecha_es(value):
    if not value:
        return "Fecha por confirmar"
    parsed = date.fromisoformat(value)
    months = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
    return f"{parsed.day} de {months[parsed.month - 1]} de {parsed.year}"


def remove_generated(path):
    """Solo permite borrar los destinos generados directos del proyecto."""
    if path.is_symlink() or path.resolve().parent != ROOT:
        raise ContentError(f"No es seguro reemplazar el destino: {path}")
    if path.name != "dist" and not path.name.startswith(".build-"):
        raise ContentError(f"Destino no permitido: {path}")
    if path.exists():
        shutil.rmtree(path)


def write_seo(output, urls, base, published):
    namespace = "http://www.sitemaps.org/schemas/sitemap/0.9"
    ET.register_namespace("", namespace)
    sitemap = ET.Element(f"{{{namespace}}}urlset")
    if base:
        for name in urls:
            entry = ET.SubElement(sitemap, f"{{{namespace}}}url")
            ET.SubElement(entry, f"{{{namespace}}}loc").text = base + name
    ET.ElementTree(sitemap).write(output / "sitemap.xml", encoding="utf-8", xml_declaration=True)
    robots = "User-agent: *\n" + ("Allow: /\n" if published else "Disallow: /\n")
    if base:
        robots += f"Sitemap: {base}sitemap.xml\n"
    (output / "robots.txt").write_text(robots, encoding="utf-8")
    (output / ".nojekyll").touch()


def retry_locked(operation):
    """Windows puede retener brevemente los archivos recién generados."""
    for delay in (0.15, 0.3, 0.6, 1.2, 2.4):
        try:
            return operation()
        except PermissionError:
            time.sleep(delay)
    return operation()


def publish_generated(output):
    destination = ROOT / 'dist'
    if (output.is_symlink() or output.resolve().parent != ROOT or
            not output.name.startswith('.build-') or destination.is_symlink()):
        raise ContentError('Destino de construcción no seguro.')
    previous = ROOT / f'.build-previous-{uuid4().hex}'
    if destination.exists():
        retry_locked(lambda: destination.replace(previous))
    try:
        retry_locked(lambda: output.replace(destination))
    except OSError:
        if previous.exists():
            retry_locked(lambda: previous.replace(destination))
        raise
    if previous.exists():
        try:
            retry_locked(lambda: remove_generated(previous))
        except PermissionError:
            print(f'Vista previa actualizada; copia anterior retenida temporalmente en {previous}', file=sys.stderr)


def build(base_url=None):
    sync_links(ROOT)
    preaching_images = sync_preaching(ROOT)
    data = load_data(ROOT)
    add_previews(data['predicaciones'], preaching_images)
    base = (base_url if base_url is not None else data["configuracion"]["url_sitio"]).strip()
    if base:
        parts = https_url(base, "URL del sitio")
        if parts.query or parts.fragment:
            raise ContentError("URL del sitio: no use consultas ni fragmentos.")
        base = base.rstrip("/") + "/"
    if data["configuracion"]["publicado"] and not base:
        raise ContentError("configuracion.url_sitio en SQLite: indique la URL antes de activar publicado.")
    env = Environment(loader=FileSystemLoader(ROOT / "templates"),
                      autoescape=select_autoescape(["html", "xml"]), undefined=StrictUndefined)
    env.filters["fecha"] = fecha_es
    env.filters["whatsapp"] = lambda number: number.lstrip("+")
    env.filters["telefono"] = lambda number: number
    env.filters["markdown"] = lambda text: render_markdown(text, ROOT)
    countries = {row["id"]: row for row in data["paises"]}
    churches = {row["id"]: row for row in data["congregaciones"]}
    predicaciones_ordenadas = sorted(data["predicaciones"], key=lambda row: row["fecha"], reverse=True)
    activities = current_activities(sorted(data["actividades"], key=lambda row: row["fecha"] or "9999"), churches, countries)
    upcoming = activities
    weekly = current_activities(load_weekly(ROOT, churches), churches, countries, date_field="hasta")
    congregation_groups = [dict(
        iglesia=church,
        semanal=[item for item in weekly if item['congregacion'] == church['id']],
        actividades=[item for item in activities if item['congregacion'] == church['id']],
        ministerios=church['ministerios_locales'],
    ) for church in data['congregaciones']]
    assigned_ministries = {item['id'] for group in congregation_groups for item in group['ministerios']}
    context = dict(data, pais_por_id=countries, congregacion_por_id=churches,
                   agenda_semanal=weekly, grupos_congregaciones=congregation_groups,
                   ministerios_sin_asignar=[item for item in data['ministerios'] if item['id'] not in assigned_ministries],
                   pastor_principal=load_principal_pastor(ROOT),
                   predicaciones_ordenadas=predicaciones_ordenadas, agenda=activities, proximas=upcoming,
                   vida_secciones=load_sections(ROOT, data['ministerios']),
                   encargados=load_encargados(ROOT),
                   faith=json.loads((ROOT / 'content/declaracion-fe.json').read_text(encoding='utf-8')),
                   faith_contact=json.loads((ROOT / 'content/contacto-fe.json').read_text(encoding='utf-8')),
                   nav=PAGES, base_url=base, year=date.today().year,
                   security_policy=SECURITY_POLICY)
    # mkdir hereda los permisos del proyecto. mkdtemp aplica permisos privados
    # que Windows conservaría al renombrar la carpeta a dist.
    output = ROOT / f".build-{uuid4().hex}"
    output.mkdir()
    filenames = []
    try:
        shutil.copytree(ROOT / "assets", output / "assets", ignore=shutil.ignore_patterns(".gitkeep"))
        shutil.copytree(ROOT / "server", output / "api")
        shutil.copyfile(ROOT / "content/preaching-feed.json", output / "api/preaching-feed.json")
        # Las únicas copias públicas son datos doctrinales, nunca configuración ni secretos.
        for source, name in [('declaracion-fe.json', 'doctrine.json'), ('contacto-fe.json', 'options.json')]:
            shutil.copyfile(ROOT / 'content' / source, output / 'api' / name)
        (output / ".htaccess").write_text(
            env.get_template("hostinger.htaccess").render(security_policy=SECURITY_POLICY),
            encoding="utf-8")
        def render(template, filename, title, description, active, **extra):
            html = env.get_template(template).render(**context, filename=filename,
                page_title=title, description=description, active=active, **extra)
            (output / filename).write_text(html, encoding="utf-8")
            filenames.append(filename)
        for slug, title, description in PAGES:
            if slug == "index":
                description = data["configuracion"]["descripcion"]
            render(slug + ".html", slug + ".html", title, description, slug)
        for church in data["congregaciones"]:
            render("congregacion.html", f"congregacion-{church['id']}.html",
                   church["nombre"], church["descripcion"], "congregaciones", congregacion=church)
        write_seo(output, filenames, base, data["configuracion"]["publicado"])
        count = verify_site(output)
        publish_generated(output)
    finally:
        if output.exists():
            try:
                retry_locked(lambda: remove_generated(output))
            except PermissionError:
                print(f'Carpeta temporal bloqueada por Windows: {output}', file=sys.stderr)
    print(f"Sitio generado y verificado: {count} páginas en {ROOT / 'dist'}")
    if not base:
        print("Vista previa: canonical y sitemap público se completarán al configurar la URL o desplegar con Actions.")
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default=os.environ.get("SITE_URL"), help="URL HTTPS final, incluido el repositorio.")
    args = parser.parse_args()
    try:
        build(args.base_url)
    except (ContentError, TemplateError, OSError) as exc:
        print(f"No se pudo generar el sitio: {exc}", file=sys.stderr)
        sys.exit(1)
