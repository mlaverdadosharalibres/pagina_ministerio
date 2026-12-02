"""Agenda semanal editable, separada del catálogo de servicios."""
from configparser import ConfigParser, Error
from datetime import date
from .data import ContentError, validate_string


def load_weekly(root, churches):
    path = root / 'agenda_semanal.ini'
    if not path.exists():
        return []
    config = ConfigParser(interpolation=None)
    try:
        config.read_string(path.read_text(encoding='utf-8-sig'))
    except Error as exc:
        raise ContentError(f'agenda_semanal.ini: {exc}') from exc
    result = []
    fields = ('titulo', 'dia', 'hora', 'fin', 'periodo', 'lugar', 'dirige', 'descripcion', 'congregacion', 'hasta')
    for ident in config.sections():
        item = {key: config[ident].get(key, '').strip() for key in fields}
        item['id'] = ident
        validate_string('id', ident, f'agenda_semanal.ini [{ident}]', root)
        for key in ('titulo', 'dia', 'hora', 'lugar'):
            if not item[key]:
                raise ContentError(f'agenda_semanal.ini [{ident}]: falta {key}.')
        for key in ('hora', 'fin'):
            validate_string('hora', item[key], f'agenda_semanal.ini [{ident}] {key}', root)
        if item['fin'] and item['fin'] <= item['hora']:
            raise ContentError(f'agenda_semanal.ini [{ident}]: fin debe ser posterior a hora.')
        if item['congregacion'] not in churches:
            raise ContentError(f'agenda_semanal.ini [{ident}]: congregación desconocida.')
        if item['hasta']:
            try:
                date.fromisoformat(item['hasta'])
            except ValueError as exc:
                raise ContentError(f'agenda_semanal.ini [{ident}]: hasta debe ser AAAA-MM-DD.') from exc
        result.append(item)
    return result
