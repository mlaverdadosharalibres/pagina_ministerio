"""Administración local SQLite: menú opcional y comandos listar/agregar/editar."""

import argparse
import json
from _common import ROOT, run
from site_builder.admin import list_records, modify, table_info
from site_builder.backups import backup_database
from site_builder.database import EDITABLE_TABLES, get_connection
from site_builder.data import ContentError


def show(value):
    print(json.dumps(value, ensure_ascii=False, indent=2))


def value(text):
    return None if text == 'NULL' else text


def fields(pairs):
    result = {}
    for key, text in pairs or []:
        if key in result:
            raise ContentError(f'Campo repetido: {key}')
        result[key] = value(text)
    return result


def menu():
    print('MINISTERIO EVANGELÍSTICO — Administración local de datos públicos')
    while True:
        print('\n1. Ver registros\n2. Agregar registro\n3. Modificar registro\n4. Ver estructura\n5. Crear respaldo\n0. Salir')
        option = input('Opción: ').strip()
        if option == '0':
            return
        try:
            if option == '5':
                print(backup_database(ROOT))
                continue
            if option not in {'1','2','3','4'}:
                print('Elija una opción entre 0 y 5.')
                continue
            print('Tablas:', ', '.join(EDITABLE_TABLES))
            table = input('Tabla: ').strip()
            with get_connection(ROOT) as conn:
                info = table_info(conn, table)
            if option == '1':
                show(list_records(ROOT, table))
            elif option == '4':
                show(info)
            else:
                keys = None
                if option == '3':
                    keys = {r['name']: value(input(f"Clave {r['name']}: ")) for r in info if r['pk']}
                show(info)
                print('Introduzca campos. Campo vacío termina. Valor NULL significa ausencia; valor vacío es texto vacío.')
                changes = {}
                while True:
                    column = input('Campo: ').strip()
                    if not column:
                        break
                    changes[column] = value(input('Valor: '))
                show({'tabla': table, 'clave': keys, 'cambios': changes})
                if input('Guardar estos cambios con respaldo previo [s/N]: ').strip().lower() == 's':
                    show(modify(ROOT, table, changes, keys))
        except (ContentError, OSError, ValueError) as exc:
            print('No se guardó la operación:', exc)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('accion', nargs='?', choices=('listar','estructura','agregar','editar','backup'))
    parser.add_argument('tabla', nargs='?', choices=EDITABLE_TABLES)
    parser.add_argument('--campo', action='append', nargs=2, metavar=('NOMBRE','VALOR'))
    parser.add_argument('--clave', action='append', nargs=2, metavar=('NOMBRE','VALOR'))
    args = parser.parse_args()
    if not args.accion:
        menu()
    elif args.accion == 'backup':
        print(backup_database(ROOT))
    elif not args.tabla:
        parser.error('Indique una tabla.')
    elif args.accion == 'listar':
        show(list_records(ROOT, args.tabla))
    elif args.accion == 'estructura':
        with get_connection(ROOT) as conn:
            show(table_info(conn, args.tabla))
    else:
        if args.accion == 'agregar' and args.clave:
            parser.error('En agregar, indique la clave con --campo.')
        show(modify(ROOT, args.tabla, fields(args.campo), fields(args.clave) if args.accion == 'editar' else None))


if __name__ == '__main__':
    run(main)
