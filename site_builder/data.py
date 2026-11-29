"""Esquemas sencillos y validación de contenido público, sin dependencias extra."""

import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit


class ContentError(ValueError):
    """Error corregible en los datos públicos o en una importación legada."""


SOCIAL = {"nombre": str, "url": str}
SCHEMAS = {
    "configuracion": {"url_sitio": str, "publicado": bool, "descripcion": str},
    "iglesia": {"nombre": str, "nombre_corto": str, "lema": str,
                "referencia": str, "identidad": str, "presentacion": str,
                "historia": str, "mision": str, "vision": str,
                "fe": [{"titulo": str, "texto": str}]},
    "paises": [{"id": str, "nombre": str, "ejemplo": bool}],
    "congregaciones": [{"id": str, "nombre": str, "pais": str,
        "region": str, "ciudad": str, "direccion": str, "pastor": str,
        "telefono": str, "whatsapp": str, "correo": str, "mapa": str,
        "redes": [SOCIAL], "foto": str, "descripcion": str,
        "cultos": [{"dia": str, "hora": str, "nombre": str}], "ejemplo": bool}],
    "pastores": [{"id": str, "nombre": str, "cargo": str,
                  "descripcion": str, "foto": str, "ejemplo": bool}],
    "ministerios": [{"id": str, "nombre": str, "descripcion": str,
                     "foto": str, "ejemplo": bool}],
    "predicaciones": [{"id": str, "titulo": str, "predicador": str,
        "fecha": str, "congregacion": str, "texto_biblico": str,
        "descripcion": str, "audio": str, "youtube": str,
        "categoria": str, "ejemplo": bool}],
    "actividades": [{"id": str, "titulo": str, "fecha": str, "hora": str,
        "congregacion": str, "descripcion": str, "foto": str, "ejemplo": bool}],
    "galeria": [{"id": str, "titulo": str, "foto": str, "alt": str,
                 "descripcion": str, "congregacion": str, "ejemplo": bool}],
    "contactos": {"correo": str, "telefono": str, "whatsapp": str,
                  "texto": str, "redes": [SOCIAL]},
}
NONEMPTY = {"id", "nombre", "nombre_corto", "titulo", "pais", "congregacion",
            "alt", "dia", "url", "descripcion", "presentacion", "referencia",
            "identidad", "historia", "mision", "vision", "texto", "cargo",
            "lema", "predicador", "texto_biblico", "categoria"}


def fail(location, message):
    raise ContentError(f"{location}: {message}")


def https_url(value, location):
    try:
        parts = urlsplit(value)
        if (parts.scheme != "https" or not parts.hostname or parts.username
                or parts.password or any(c.isspace() for c in value)
                or "\\" in value):
            fail(location, "utilice una URL pública https:// válida.")
        return parts
    except ValueError as exc:
        fail(location, f"URL inválida ({exc}).")


def local_asset(value, root, location):
    path = Path(value)
    if ("\\" in value or not value.startswith("assets/")
            or ".." in path.parts or "?" in value or "#" in value):
        fail(location, "use una ruta relativa dentro de assets/, sin '..'.")
    resolved = (root / path).resolve()
    if not resolved.is_relative_to((root / "assets").resolve()) or not resolved.is_file():
        fail(location, f"archivo inexistente o fuera de assets/: {value}")


def validate(schema, value, location, root, field=""):
    if isinstance(schema, dict):
        if not isinstance(value, dict):
            fail(location, "debe ser un objeto JSON.")
        for key in schema:
            if key not in value:
                fail(location, f"falta el campo obligatorio '{key}'.")
            validate(schema[key], value[key], f"{location}.{key}", root, key)
        unknown = value.keys() - schema.keys()
        if unknown:
            fail(location, f"campos desconocidos: {', '.join(sorted(unknown))}.")
    elif isinstance(schema, list):
        if not isinstance(value, list):
            fail(location, "debe ser una lista JSON.")
        for index, item in enumerate(value):
            validate(schema[0], item, f"{location}[{index}]", root)
    elif type(value) is not schema:
        fail(location, f"tipo incorrecto; se esperaba {schema.__name__}.")
    elif schema is str:
        validate_string(field, value, location, root)


def validate_string(field, value, location, root):
    if field in NONEMPTY and not value.strip():
        fail(location, "no puede quedar vacío.")
    if field == "id" and not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value):
        fail(location, "use minúsculas, números y guiones para el identificador.")
    if not value:
        return
    if field == "fecha":
        try:
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
                raise ValueError()
            date.fromisoformat(value)
        except ValueError:
            fail(location, "fecha inválida; use AAAA-MM-DD o una cadena vacía.")
    if field == "hora" and not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", value):
        fail(location, "use HH:MM en formato de 24 horas o una cadena vacía.")
    if field == "correo" and not re.fullmatch(r"[^\s@<>?&#]+@[^\s@<>?&#]+\.[^\s@<>?&#]+", value):
        fail(location, "correo inválido; deje vacío si aún no se conoce.")
    if field in {"telefono", "whatsapp"} and not re.fullmatch(r"\+?[1-9]\d{6,14}", value):
        fail(location, "use código de país y número, sin espacios, o deje vacío.")
    if field in {"url", "mapa", "url_sitio", "youtube"}:
        parts = https_url(value, location)
        if field == "youtube" and parts.hostname not in {"youtube.com", "www.youtube.com", "youtu.be", "m.youtube.com"}:
            fail(location, "el enlace debe pertenecer a YouTube.")
        if field == "url_sitio" and (parts.query or parts.fragment):
            fail(location, "la URL del sitio no puede contener consultas ni fragmentos.")
    if field in {"foto", "audio"}:
        if field == "audio" and value.startswith("https://"):
            https_url(value, location)
        else:
            local_asset(value, root, location)
            allowed = {".mp3", ".ogg", ".wav", ".m4a"} if field == "audio" else {".webp", ".jpg", ".jpeg", ".png", ".svg"}
            if Path(value).suffix.lower() not in allowed:
                fail(location, "formato de archivo no admitido.")


def load_data(root, source_dir=None):
    """Lector legado: se usa exclusivamente para importar JSON y sus pruebas."""
    result = {}
    for name, schema in SCHEMAS.items():
        path = (source_dir or root / "data") / f"{name}.json"
        try:
            value = json.loads(path.read_text(encoding="utf-8-sig"))
        except FileNotFoundError:
            fail(str(path), "falta el archivo JSON.")
        except json.JSONDecodeError as exc:
            fail(path.name, f"JSON inválido en línea {exc.lineno}, columna {exc.colno}: {exc.msg}")
        except UnicodeError:
            fail(path.name, "guarde el archivo con codificación UTF-8.")
        validate(schema, value, path.name, root)
        if isinstance(value, list):
            ids = [row["id"] for row in value]
            if len(ids) != len(set(ids)):
                fail(path.name, "hay identificadores 'id' duplicados.")
        result[name] = value
    validate_relationships(result)
    return result


def validate_payload(result, root):
    """Validación compartida de los datos normalizados que reciben las plantillas."""
    for name, schema in SCHEMAS.items():
        validate(schema, result[name], name, root)
    validate_relationships(result)


def validate_relationships(result):
    countries = {row["id"] for row in result["paises"]}
    churches = {row["id"] for row in result["congregaciones"]}
    for name in ("congregaciones", "predicaciones", "actividades", "galeria"):
        for index, row in enumerate(result[name]):
            field, valid = ("pais", countries) if name == "congregaciones" else ("congregacion", churches)
            if row[field] not in valid:
                fail(f"{name}.json[{index}].{field}", f"identificador inexistente: {row[field]}")
            if name == "galeria" and not row["foto"]:
                fail(f"galeria.json[{index}].foto", "indique un archivo de imagen existente.")
