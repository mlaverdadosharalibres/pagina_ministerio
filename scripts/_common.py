"""Arranque compartido de las herramientas de consola locales."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def run(action):
    from site_builder.data import ContentError
    import sqlite3
    try:
        action()
    except (KeyboardInterrupt, EOFError):
        print('\nOperación cancelada.')
    except (ContentError, OSError, sqlite3.Error, ValueError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        sys.exit(1)
