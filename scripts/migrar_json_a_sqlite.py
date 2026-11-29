"""Importación inicial. No elimina JSON ni sobrescribe cambios posteriores en SQLite."""
import argparse
import json
from _common import ROOT, run
from site_builder.migration import migrate, archive_json

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--origen', help='Carpeta de JSON relativa al proyecto, por ejemplo backup/json_original.')
    parser.add_argument('--archivar', action='store_true', help='Mover JSON de data/ al respaldo tras comprobar igualdad completa.')
    args = parser.parse_args()
    result = migrate(ROOT, ROOT / args.origen if args.origen else None)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.archivar:
        print('Originales archivados:', archive_json(ROOT) or 'Ya estaban archivados.')

if __name__ == '__main__':
    run(main)
