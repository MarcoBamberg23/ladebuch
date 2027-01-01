import csv
import io
import re
from datetime import date

from pydantic import ValidationError

from .calculations import ladevorgang_dict
from .db import ladevorgang_einfuegen
from .models import LadevorgangEingabe, fehler_text

FELDER = [
    'datum', 'ort_ladesaeule', 'typ', 'anbieter_tarif', 'start_soc', 'end_soc',
    'geladene_kwh', 'ladezeit_min', 'kosten_eur', 'zahlungsart_sonderfall', 'bemerkungen',
]
PFLICHTFELDER = ['datum', 'typ', 'geladene_kwh']

KANDIDATEN = {
    'datum': ['datum', 'date', 'tag', 'ladedatum'],
    'ort_ladesaeule': ['ort_ladesaeule', 'ort', 'ladesaeule', 'ladesäule', 'standort',
                       'ladeort', 'location', 'säule'],
    'typ': ['typ', 'type', 'ladeart', 'ac/dc', 'ac_dc', 'ladeTyp'],
    'anbieter_tarif': ['anbieter_tarif', 'anbieter', 'tarif', 'anbieter/tarif', 'provider',
                       'anbieter tarif'],
    'start_soc': ['start_soc', 'soc_start', 'start soc', 'soc start', 'start',
                  'start-soc', 'soc zu beginn'],
    'end_soc': ['end_soc', 'soc_ende', 'end soc', 'soc ende', 'ende', 'end-soc'],
    'geladene_kwh': ['geladene_kwh', 'kwh', 'geladen', 'geladene kwh', 'energie',
                     'kwh geladen', 'menge', 'geladene energie'],
    'ladezeit_min': ['ladezeit_min', 'ladezeit', 'ladezeit min', 'dauer', 'minuten',
                     'zeit', 'ladedauer'],
    'kosten_eur': ['kosten_eur', 'kosten', 'kosten eur', 'preis', 'euro', 'betrag',
                   'kosten (€)', 'kosten in eur'],
    'zahlungsart_sonderfall': ['zahlungsart_sonderfall', 'zahlungsart', 'sonderfall',
                               'zahlungsart/sonderfall', 'besonderheit'],
    'bemerkungen': ['bemerkungen', 'bemerkung', 'notiz', 'notizen', 'kommentar',
                    'anmerkung'],
}


def _norm(wert: str) -> str:
    wert = (wert or '').lower()
    for quelle, ziel in (('ä', 'ae'), ('ö', 'oe'), ('ü', 'ue'), ('ß', 'ss')):
        wert = wert.replace(quelle, ziel)
    return re.sub(r'[^a-z0-9]+', '', wert)


def parse_zahl(wert):
    if wert is None:
        return None
    s = str(wert).strip()
    if not s:
        return None
    s = s.replace('€', '').replace('kWh', '').replace('km', '').replace('%', '')
    s = s.replace('\u00a0', ' ').replace(' ', '').strip()
    if not s or s in ('-', '–', '—'):
        return None
    if ',' in s and '.' in s:
        if s.rfind(',') > s.rfind('.'):
            s = s.replace('.', '').replace(',', '.')
        else:
            s = s.replace(',', '')
    elif ',' in s:
        s = s.replace(',', '.')
    elif re.fullmatch(r'-?\d{1,3}(\.\d{3})+', s):
        s = s.replace('.', '')
    try:
        return float(s)
    except ValueError:
        return None


def parse_datum(wert):
    if wert is None:
        return None
    s = str(wert).strip()
    if not s:
        return None
    for fmt in ('%Y-%m-%d', '%d.%m.%Y', '%d.%m.%y', '%Y/%m/%d', '%d/%m/%Y'):
        try:
            from datetime import datetime
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def parse_typ(wert):
    if wert is None:
        return None
    s = str(wert).strip().upper()
    if s.startswith('AC'):
        return 'AC'
    if s.startswith('DC'):
        return 'DC'
    return None


def parse_sonderfall(wert) -> str:
    s = (wert or '').strip().lower()
    if not s or s == 'normal':
        return 'Normal'
    if 'kostenlos' in s or 'free' in s:
        return 'Kostenlos'
    if 'bonus' in s or 'coin' in s:
        return 'Bonus/Coins'
    if 'gutschrift' in s or 'credit' in s:
        return 'Gutschrift'
    return 'Normal'


def _delimiter_erkennen(text: str) -> str:
    probe = text[:4096]
    return max((';', ',', '\t', '|'), key=lambda d: probe.count(d))


def _lesbare_zeilen(text: str):
    delimiter = _delimiter_erkennen(text)
    return delimiter, list(csv.reader(io.StringIO(text), delimiter=delimiter))


def analysiere_csv(content: str) -> dict:
    delimiter, zeilen = _lesbare_zeilen(content)
    zeilen = [z for z in zeilen if any((zelle or '').strip() for zelle in z)]
    if not zeilen:
        raise ValueError('Die CSV-Datei ist leer.')
    header = [h.strip() for h in zeilen[0]]
    daten = zeilen[1:]

    vorschlag = {}
    for feld in FELDER:
        kandidaten = {_norm(k) for k in KANDIDATEN[feld]}
        vorschlag[feld] = next((h for h in header if _norm(h) in kandidaten), None)

    return {
        'delimiter': delimiter,
        'spalten': header,
        'vorschau': daten[:5],
        'zeilen_gesamt': len(daten),
        'mapping_vorschlag': vorschlag,
    }


def _baue_vorgang(roh: dict) -> LadevorgangEingabe:
    datum = parse_datum(roh.get('datum'))
    if datum is None:
        raise ValueError(f"Datum: ungültiger oder fehlender Wert ({roh.get('datum')!r})")
    typ = parse_typ(roh.get('typ'))
    if typ is None:
        raise ValueError(f"Typ: 'AC' oder 'DC' erwartet ({roh.get('typ')!r})")
    kwh = parse_zahl(roh.get('geladene_kwh'))
    if kwh is None or kwh <= 0:
        raise ValueError(f"Geladene kWh: positive Zahl erwartet ({roh.get('geladene_kwh')!r})")
    kosten = parse_zahl(roh.get('kosten_eur'))
    if kosten is None:
        kosten = 0.0

    daten = {
        'datum': datum,
        'ort_ladesaeule': (roh.get('ort_ladesaeule') or '').strip(),
        'typ': typ,
        'anbieter_tarif': (roh.get('anbieter_tarif') or '').strip(),
        'start_soc': parse_zahl(roh.get('start_soc')),
        'end_soc': parse_zahl(roh.get('end_soc')),
        'geladene_kwh': kwh,
        'ladezeit_min': parse_zahl(roh.get('ladezeit_min')),
        'kosten_eur': kosten,
        'zahlungsart_sonderfall': parse_sonderfall(roh.get('zahlungsart_sonderfall')),
        'bemerkungen': (roh.get('bemerkungen') or '').strip(),
    }
    try:
        return LadevorgangEingabe(**daten)
    except ValidationError as e:
        raise ValueError(fehler_text(e)) from e


def importiere_csv(conn, content: str, mapping: dict) -> dict:
    delimiter, zeilen = _lesbare_zeilen(content)
    if not zeilen:
        raise ValueError('Die CSV-Datei ist leer.')
    header = [h.strip() for h in zeilen[0]]
    index = {h: i for i, h in enumerate(header)}

    for pflicht in PFLICHTFELDER:
        if not mapping.get(pflicht) or mapping[pflicht] not in index:
            raise ValueError(f'Pflichtfeld "{pflicht}" ist keiner CSV-Spalte zugeordnet.')

    importiert = 0
    fehler = []
    for nr, zeile in enumerate(zeilen[1:], start=2):
        if not any((zelle or '').strip() for zelle in zeile):
            continue

        def wert(feld):
            spalte = mapping.get(feld)
            if not spalte or spalte not in index:
                return None
            i = index[spalte]
            return zeile[i] if i < len(zeile) else None

        roh = {feld: wert(feld) for feld in FELDER}
        try:
            vorgang = _baue_vorgang(roh)
        except ValueError as e:
            fehler.append({'zeile': nr, 'grund': str(e)})
            continue
        ladevorgang_einfuegen(conn, vorgang)
        importiert += 1

    return {'importiert': importiert, 'fehler': fehler}


def _csv_wert(wert) -> str:
    if wert is None:
        return ''
    if isinstance(wert, float):
        return f'{wert:.6f}'.rstrip('0').rstrip('.').replace('.', ',')
    return str(wert)


def export_csv(conn, tabelle: str):
    if tabelle == 'ladevorgaenge':
        header = ['id'] + FELDER + ['preis_pro_kwh', 'ladeleistung_kw', 'jahr', 'monat']
        rows = conn.execute('SELECT * FROM ladevorgaenge ORDER BY datum, id').fetchall()
        daten = [[ladevorgang_dict(r)[h] for h in header] for r in rows]
        dateiname = 'ladevorgaenge.csv'
    elif tabelle == 'monats-km':
        header = ['monat', 'km_start', 'km_ende']
        rows = conn.execute('SELECT * FROM monats_km ORDER BY monat').fetchall()
        daten = [[r[h] for h in header] for r in rows]
        dateiname = 'monats_km.csv'
    elif tabelle == 'einstellungen':
        header = ['uebernahmedatum', 'km_start_uebernahme', 'aktueller_km_stand']
        row = conn.execute('SELECT * FROM einstellungen WHERE id = 1').fetchone()
        daten = [[row[h] for h in header]] if row else []
        dateiname = 'einstellungen.csv'
    else:
        raise ValueError(f'Unbekannte Tabelle: {tabelle}')

    output = io.StringIO()
    writer = csv.writer(output, delimiter=';', lineterminator='\r\n')
    writer.writerow(header)
    for zeile in daten:
        writer.writerow([_csv_wert(w) for w in zeile])
    return dateiname, output.getvalue()
