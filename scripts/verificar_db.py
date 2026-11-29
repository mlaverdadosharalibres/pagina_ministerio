"""Revisa integridad, relaciones, registros y archivos referenciados."""
import json
from _common import ROOT, run
from site_builder.database import get_connection, check_database, load_from_connection

def main():
    with get_connection(ROOT) as conn:
        conn.execute('BEGIN')
        load_from_connection(conn, ROOT, public_only=False)
        print(json.dumps(check_database(conn), ensure_ascii=False, indent=2))

if __name__ == '__main__':
    run(main)
