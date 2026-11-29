"""Información opcional del encargado y su esposa por identificador de congregación."""
import json

from .data import ContentError, local_asset


def load_encargados(root):
    path = root / 'content/encargados.json'
    if not path.exists():
        return {}
    try:
        values = json.loads(path.read_text(encoding='utf-8'))
    except (ValueError, OSError) as exc:
        raise ContentError(f'content/encargados.json: {exc}') from exc
    if not isinstance(values, dict):
        raise ContentError('content/encargados.json: use un objeto por ID_IGLESIA.')
    for identifier, item in values.items():
        if not isinstance(item, dict) or set(item) != {'esposa', 'foto'}:
            raise ContentError(f'encargados [{identifier}]: indique esposa y foto.')
        if any(not isinstance(value, str) for value in item.values()):
            raise ContentError(f'encargados [{identifier}]: esposa y foto deben ser textos.')
        if item['foto']:
            local_asset(item['foto'], root, f'encargados [{identifier}] foto')
    return values
