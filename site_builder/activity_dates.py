"""Vigencia por día local de la congregación; los archivos históricos se conservan."""
from datetime import datetime
from zoneinfo import ZoneInfo

def activity_zone(church, countries):
    country = countries.get(church.get('pais', ''), {}).get('nombre', '').casefold()
    return 'America/Guayaquil' if country == 'ecuador' else 'America/Santiago'

def current_activities(items, churches, countries, date_field='fecha', now=None):
    result = []
    for original in items:
        item = dict(original)
        zone = activity_zone(churches.get(item['congregacion'], {}), countries)
        today = (now.astimezone(ZoneInfo(zone)) if now else datetime.now(ZoneInfo(zone))).date().isoformat()
        expires = item.get(date_field, '')
        if expires and expires < today:
            continue
        item['expires_on'] = expires
        item['timezone'] = zone
        result.append(item)
    return result
