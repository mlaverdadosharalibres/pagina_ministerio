"""Importa datos públicos y horarios del Excel, con respaldo y sin duplicar congregaciones."""
import argparse
from decimal import Decimal
import json
from pathlib import Path
import shutil
import sys
import unicodedata
from urllib.parse import urlencode
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from site_builder.backups import backup_database
from site_builder.database import get_connection, load_from_connection
from site_builder.data import validate_string

def normalized(value):
    return ''.join(c for c in unicodedata.normalize('NFD', value.casefold()) if not unicodedata.combining(c))

def read_sheets(path):
    ns = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    result = []
    with zipfile.ZipFile(path) as archive:
        strings = [''.join(e.itertext()) for e in ET.fromstring(archive.read('xl/sharedStrings.xml')).findall('s:si', ns)] if 'xl/sharedStrings.xml' in archive.namelist() else []
        for name in ['xl/worksheets/sheet1.xml', 'xl/worksheets/sheet2.xml']:
            rows = []
            for row in ET.fromstring(archive.read(name)).findall('.//s:sheetData/s:row', ns):
                values = {}
                for cell in row.findall('s:c', ns):
                    value = cell.find('s:v', ns)
                    text = value.text if value is not None else ''
                    if cell.get('t') == 's': text = strings[int(text)]
                    if cell.get('t') == 'inlineStr': text = ''.join(cell.find('s:is', ns).itertext())
                    values[''.join(c for c in cell.get('r') if c.isalpha())] = (text or '').strip()
                if any(values.values()): rows.append(values)
            header = rows.pop(0)
            result.append([{label: row.get(column, '') for column, label in header.items()} for row in rows if row.get('A')])
    return result

def excel_time(value):
    if ':' in value: return value
    fraction = Decimal(value)
    if not 0 <= fraction < 1: raise ValueError('Hora Excel fuera de rango.')
    minutes = int((fraction * 1440).quantize(Decimal('1')))
    if minutes >= 1440: raise ValueError('Hora fuera de rango.')
    return f'{minutes // 60:02d}:{minutes % 60:02d}'

def import_excel(path):
    churches, schedules = read_sheets(path)
    ids = [row['ID_IGLESIA'] for row in churches]
    if len(set(ids)) != len(ids): raise ValueError('IDs duplicados en Excel.')
    for row in churches:
        validate_string('id', row['ID_IGLESIA'], 'Excel: ID_IGLESIA', ROOT)
        if not row['PAIS'] or not row['CIUDAD'] or not row['NOMBRE ENCARGADO']: raise ValueError('Faltan datos de congregación.')
    for row in schedules:
        if row['ID_IGLESIA'] not in ids: raise ValueError('Horario sin congregación en Excel.')
        row['HORA'] = excel_time(row['HORA'])
        validate_string('hora', row['HORA'], 'Excel: HORA', ROOT)
    backup = backup_database(ROOT)
    metadata_file = ROOT / 'content/encargados.json'
    metadata = json.loads(metadata_file.read_text(encoding='utf-8')) if metadata_file.exists() else {}
    with get_connection(ROOT, readonly=False) as conn:
        conn.execute('BEGIN IMMEDIATE')
        for row in churches:
            identifier = row['ID_IGLESIA']
            country = next((p for p in conn.execute('SELECT * FROM paises') if normalized(p['nombre']) == normalized(row['PAIS'])), None)
            if country is None: raise ValueError('País no registrado: ' + row['PAIS'])
            old = conn.execute('SELECT * FROM congregaciones WHERE id=?', (identifier,)).fetchone()
            city = {'CALDERON': 'Calderón'}.get(row['CIUDAD'], row['CIUDAD'].title())
            slug = normalized(city).replace(' ', '-')
            photo = old['foto'] if old else ''
            metadata.setdefault(identifier, {'esposa': '', 'foto': ''})['esposa'] = row.get('ESPOSA', '')
            folders = [folder for folder in path.parent.glob('*/*') if folder.is_dir() and normalized(folder.name) == normalized(city)]
            if folders:
                images = list(folders[0].iterdir())
                for prefix, destination, needed in [('interior', f'assets/images/congregaciones/{slug}-interior.jpeg', not photo), ('encargados', f'assets/images/encargados/{identifier}.jpeg', not metadata[identifier]['foto'])]:
                    source = next((f for f in images if f.is_file() and normalized(f.stem).startswith(prefix) and f.suffix.lower() in {'.jpg', '.jpeg'}), None)
                    if source and needed:
                        target = ROOT / destination
                        target.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(source, target)
                        if prefix == 'interior': photo = destination
                        else: metadata[identifier]['foto'] = destination
            location = row.get('LINK_MAPS', '')
            location = location if location.startswith('https://') else 'https://www.google.com/maps/search/?' + urlencode({'api': '1', 'query': location}) if location else ''
            if old:
                conn.execute('UPDATE congregaciones SET ciudad=?,direccion=?,pastor_texto=?,foto=?,mapa=? WHERE id=?', (city, row['DIRECCION'], row['NOMBRE ENCARGADO'], photo, location, identifier))
            else:
                conn.execute('INSERT INTO congregaciones (id,nombre,pais_id,ciudad,direccion,pastor_texto,descripcion,foto,mapa,orden) VALUES (?,?,?,?,?,?,?,?,?,?)',
                    (identifier, f'{city} — {country["nombre"]}', country['id'], city, row['DIRECCION'], row['NOMBRE ENCARGADO'], f'Congregación del ministerio en {city}, {country["nombre"]}.', photo, location, conn.execute('SELECT coalesce(max(orden),0)+1 FROM congregaciones').fetchone()[0]))
            if row.get('WHATSAPP'):
                conn.execute("DELETE FROM contactos WHERE congregacion_id=? AND tipo='whatsapp'", (identifier,))
                conn.execute("INSERT INTO contactos (congregacion_id,tipo,valor) VALUES (?,'whatsapp',?)", (identifier,row['WHATSAPP'].replace(' ','')))
            for key, name in [('FACEBOOK','Facebook'),('YOUTUBE','YouTube')]:
                if row.get(key):
                    conn.execute('DELETE FROM redes_sociales WHERE congregacion_id=? AND nombre=?',(identifier,name))
                    conn.execute('INSERT INTO redes_sociales (congregacion_id,nombre,url) VALUES (?,?,?)',(identifier,name,row[key]))
            church_schedules = [item for item in schedules if item['ID_IGLESIA'] == identifier]
            if church_schedules:
                conn.execute('DELETE FROM horarios WHERE congregacion_id=?',(identifier,))
                for order, item in enumerate(church_schedules):
                    day = {'MIERCOLES':'Miércoles','SABADO':'Sábado'}.get(item['DIA'],item['DIA'].capitalize())
                    conn.execute('INSERT INTO horarios (congregacion_id,dia,hora,nombre,orden) VALUES (?,?,?,?,?)',(identifier,day,item['HORA'],'Culto',order))
        load_from_connection(conn,ROOT,public_only=False)
        conn.commit()
    metadata_file.write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'Importadas {len(churches)} congregaciones y {len(schedules)} horarios. Respaldo: {backup}')

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archivo',type=Path,default=ROOT/'Congregaciones/INFO_CONGREGACIONES.xlsx')
    import_excel(parser.parse_args().archivo.resolve())
