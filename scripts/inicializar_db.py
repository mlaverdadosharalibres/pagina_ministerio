"""Crea el esquema si hace falta, sin borrar ni reemplazar datos."""
from _common import ROOT, run
from site_builder.database import initialize_database

def main():
    initialize_database(ROOT)
    print('Esquema SQLite listo: data/iglesia.db. No se reemplazaron registros.')

if __name__ == '__main__':
    run(main)
