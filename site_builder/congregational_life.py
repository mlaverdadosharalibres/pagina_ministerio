"""Bloques editoriales opcionales; SQLite conserva el catálogo de servicios."""
from pathlib import Path
from .database import read_content


def load_sections(root, ministries):
    result = {}
    for item in ministries:
        sections = {}
        for key in ('informacion', 'galeria', 'historial'):
            relative = f"content/vida-congregacional/{item['id']}/{key}.md"
            if (Path(root) / relative).exists():
                text = read_content(root, relative).strip()
                if text:
                    sections[key] = text
        result[item['id']] = sections
    return result
