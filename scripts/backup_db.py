"""Respalda SQLite de forma consistente y copia sus textos Markdown."""
from _common import ROOT, run
from site_builder.backups import backup_database

if __name__ == '__main__':
    run(lambda: print('Respaldo creado:', backup_database(ROOT)))
