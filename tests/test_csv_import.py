from datetime import date

import pytest

from app.csv_io import (
    analysiere_csv,
    export_csv,
    importiere_csv,
    parse_datum,
    parse_sonderfall,
    parse_typ,
    parse_zahl,
)

CSV_BEISPIEL = """Datum;Ort;Typ;Anbieter;Geladene kWh;Ladezeit (Min);Kosten;Bemerkung
03.11.2025;EnBW A8;DC;EnBW;40,5;30;20,00;Erste Fahrt
05.11.2025;Zuhause;AC;EVM;30;180;- €;
07.11.2025;Lidl;DC;Lidl;abc;20;5,00;Kaputte Zeile


"""


@pytest.mark.parametrize('eingabe,erwartet', [
    ('1.234,56', 1234.56),
    ('0,408', 0.408),
    ('1,234.56', 1234.56),
    ('3986', 3986.0),
    ('1.234', 1234.0),
    ('12.5', 12.5),
    ('25 %', 25.0),
    ('40,5 kWh', 40.5),
])
def test_parse_zahl(eingabe, erwartet):
    assert parse_zahl(eingabe) == pytest.approx(erwartet)


@pytest.mark.parametrize('eingabe', [None, '', '- €', '€', '-', 'abc'])
def test_parse_zahl_leer_oder_ungueltig(eingabe):
    assert parse_zahl(eingabe) is None


def test_parse_datum_formate():
    assert parse_datum('2025-11-03') == date(2025, 11, 3)
    assert parse_datum('03.11.2025') == date(2025, 11, 3)
    assert parse_datum('03.11.25') == date(2025, 11, 3)
    assert parse_datum('kein datum') is None
    assert parse_datum('') is None
    assert parse_datum(None) is None


def test_parse_typ():
    assert parse_typ('AC') == 'AC'
    assert parse_typ('dc') == 'DC'
    assert parse_typ('DC Schnelllader') == 'DC'
    assert parse_typ('Wechselstrom') is None
    assert parse_typ(None) is None


def test_parse_sonderfall():
    assert parse_sonderfall('') == 'Normal'
    assert parse_sonderfall('Normal') == 'Normal'
    assert parse_sonderfall('EnBW Coins') == 'Bonus/Coins'
    assert parse_sonderfall('kostenlos laden') == 'Kostenlos'
    assert parse_sonderfall('Gutschrift') == 'Gutschrift'
    assert parse_sonderfall(None) == 'Normal'


def test_analyse_erkennt_spalten_und_ignoriert_leerzeilen():
    analyse = analysiere_csv(CSV_BEISPIEL)
    assert analyse['delimiter'] == ';'
    assert analyse['zeilen_gesamt'] == 3
    assert len(analyse['vorschau']) == 3
    vorschlag = analyse['mapping_vorschlag']
    assert vorschlag['datum'] == 'Datum'
    assert vorschlag['typ'] == 'Typ'
    assert vorschlag['geladene_kwh'] == 'Geladene kWh'
    assert vorschlag['kosten_eur'] == 'Kosten'
    assert vorschlag['ort_ladesaeule'] == 'Ort'
    assert vorschlag['anbieter_tarif'] == 'Anbieter'
    assert vorschlag['ladezeit_min'] == 'Ladezeit (Min)'
    assert vorschlag['bemerkungen'] == 'Bemerkung'


def test_analyse_leere_datei_schlaegt_fehl():
    with pytest.raises(ValueError):
        analysiere_csv('\n\n')


def test_import_mit_fehlerzeilen(conn):
    analyse = analysiere_csv(CSV_BEISPIEL)
    ergebnis = importiere_csv(conn, CSV_BEISPIEL, analyse['mapping_vorschlag'])
    assert ergebnis['importiert'] == 2
    assert len(ergebnis['fehler']) == 1
    assert ergebnis['fehler'][0]['zeile'] == 4
    assert 'kWh' in ergebnis['fehler'][0]['grund']

    rows = conn.execute('SELECT * FROM ladevorgaenge ORDER BY id').fetchall()
    assert len(rows) == 2
    assert rows[0]['datum'] == '2025-11-03'
    assert rows[0]['geladene_kwh'] == pytest.approx(40.5)
    assert rows[0]['kosten_eur'] == pytest.approx(20.0)
    assert rows[1]['kosten_eur'] == 0.0
    assert rows[1]['ort_ladesaeule'] == 'Zuhause'
    assert rows[1]['typ'] == 'AC'


def test_import_ohne_pflicht_mapping_schlaegt_fehl(conn):
    with pytest.raises(ValueError):
        importiere_csv(conn, CSV_BEISPIEL, {'datum': 'Datum'})


def test_export_nach_import(conn):
    analyse = analysiere_csv(CSV_BEISPIEL)
    importiere_csv(conn, CSV_BEISPIEL, analyse['mapping_vorschlag'])

    dateiname, text = export_csv(conn, 'ladevorgaenge')
    assert dateiname == 'ladevorgaenge.csv'
    kopf = text.splitlines()[0]
    assert 'geladene_kwh' in kopf
    assert 'preis_pro_kwh' in kopf
    assert '40,5' in text

    _, monats_text = export_csv(conn, 'monats-km')
    assert monats_text.splitlines()[0] == 'monat;km_start;km_ende'

    _, einstellungen_text = export_csv(conn, 'einstellungen')
    assert 'uebernahmedatum' in einstellungen_text.splitlines()[0]

    with pytest.raises(ValueError):
        export_csv(conn, 'unbekannt')


def test_export_mit_dezimalkomma_und_sonderfall(conn):
    analyse = analysiere_csv(CSV_BEISPIEL)
    importiere_csv(conn, CSV_BEISPIEL, analyse['mapping_vorschlag'])
    conn.execute(
        "UPDATE ladevorgaenge SET zahlungsart_sonderfall = 'Kostenlos', kosten_eur = 0 WHERE id = 2"
    )
    _, text = export_csv(conn, 'ladevorgaenge')
    assert 'Kostenlos' in text
