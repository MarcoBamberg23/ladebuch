from datetime import date

import pytest

from app import calculations


def test_kpis(beispieldaten):
    k = calculations.kpis(beispieldaten)
    assert k['anzahl_ladevorgaenge'] == 4
    assert k['geladene_kwh_gesamt'] == pytest.approx(115.0)
    assert k['ac_kwh'] == pytest.approx(50.0)
    assert k['dc_kwh'] == pytest.approx(65.0)
    assert k['ac_anteil_prozent'] == pytest.approx(50 / 115 * 100)
    assert k['dc_anteil_prozent'] == pytest.approx(65 / 115 * 100)
    assert k['gesamtkosten_eur'] == pytest.approx(29.0)
    assert k['gewichteter_preis'] == pytest.approx(29 / 115)
    assert k['ungewichteter_preis'] == pytest.approx(0.2)
    assert k['akkukapazitaet_kwh'] == pytest.approx(115 / 220 * 100)
    assert k['akkukapazitaet_anzahl'] == 4
    assert k['gefahrene_km'] == 1000
    assert k['durchschnittsverbrauch_kwh_100km'] == pytest.approx(11.5)
    tage = (date.today() - date(2025, 11, 3)).days
    assert k['tage_seit_uebernahme'] == tage
    assert k['prognose_km_pro_jahr'] == pytest.approx(1000 / tage * 365)


def test_kpis_ohne_daten(conn):
    k = calculations.kpis(conn)
    assert k['anzahl_ladevorgaenge'] == 0
    assert k['geladene_kwh_gesamt'] == 0
    assert k['gewichteter_preis'] is None
    assert k['ungewichteter_preis'] is None
    assert k['gefahrene_km'] is None
    assert k['durchschnittsverbrauch_kwh_100km'] is None
    assert k['akkukapazitaet_kwh'] is None
    assert k['akkukapazitaet_anzahl'] == 0


def test_ladevorgang_dict_berechnete_felder(beispieldaten):
    row = beispieldaten.execute('SELECT * FROM ladevorgaenge WHERE id = 1').fetchone()
    d = calculations.ladevorgang_dict(row)
    assert d['preis_pro_kwh'] == pytest.approx(0.5)
    assert d['ladeleistung_kw'] == pytest.approx(80.0)
    assert d['jahr'] == 2025
    assert d['monat'] == '2025-11'
    assert d['geschaetzte_akkukapazitaet_kwh'] == pytest.approx(40 / 60 * 100)


def test_akkukapazitaet_ohne_soc_angaben(conn):
    conn.execute(
        "INSERT INTO ladevorgaenge (datum, typ, geladene_kwh, kosten_eur)"
        " VALUES ('2025-11-05', 'AC', 10, 5)"
    )
    row = conn.execute('SELECT * FROM ladevorgaenge').fetchone()
    assert calculations.ladevorgang_dict(row)['geschaetzte_akkukapazitaet_kwh'] is None
    assert calculations.kpis(conn)['akkukapazitaet_kwh'] is None


def test_ladevorgang_ohne_ladezeit_keine_leistung(beispieldaten):
    beispieldaten.execute('UPDATE ladevorgaenge SET ladezeit_min = NULL WHERE id = 1')
    row = beispieldaten.execute('SELECT * FROM ladevorgaenge WHERE id = 1').fetchone()
    assert calculations.ladevorgang_dict(row)['ladeleistung_kw'] is None


def test_monatliche_ladekosten(beispieldaten):
    daten = calculations.monatliche_ladekosten(beispieldaten)
    assert len(daten['jahre']) == 1
    jahr = daten['jahre'][0]
    assert jahr['jahr'] == 2025
    assert [m['monat'] for m in jahr['monate']] == ['2025-11', '2025-12']

    november = jahr['monate'][0]
    assert november['DC']['kwh'] == pytest.approx(40.0)
    assert november['DC']['preis'] == pytest.approx(0.5)
    assert november['AC']['kosten'] == pytest.approx(9.0)
    assert november['gesamt']['kwh'] == pytest.approx(70.0)
    assert november['gesamt']['kosten'] == pytest.approx(29.0)
    assert november['gesamt']['preis'] == pytest.approx(29 / 70)

    dezember = jahr['monate'][1]
    assert dezember['gesamt']['kwh'] == pytest.approx(45.0)
    assert dezember['gesamt']['kosten'] == 0.0
    assert dezember['gesamt']['preis'] == 0.0

    assert jahr['ac_gesamt']['kwh'] == pytest.approx(50.0)
    assert jahr['ac_gesamt']['kosten'] == pytest.approx(9.0)
    assert jahr['dc_gesamt']['kwh'] == pytest.approx(65.0)
    assert jahr['dc_gesamt']['kosten'] == pytest.approx(20.0)
    assert jahr['jahr_gesamt']['kwh'] == pytest.approx(115.0)
    assert jahr['jahr_gesamt']['kosten'] == pytest.approx(29.0)

    assert daten['gesamtsumme']['kwh'] == pytest.approx(115.0)
    assert daten['gesamtsumme']['preis'] == pytest.approx(29 / 115)


def test_monatsuebersicht_mit_warnung(beispieldaten):
    uebersicht = calculations.monatsuebersicht(beispieldaten)
    assert [e['monat'] for e in uebersicht] == ['2025-11', '2025-12']

    november, dezember = uebersicht
    assert november['km_start'] == 3986
    assert november['km_ende'] == 4486
    assert november['kilometer'] == 500
    assert november['geladene_kwh'] == pytest.approx(70.0)
    assert november['kosten_eur'] == pytest.approx(29.0)
    assert november['verbrauch_kwh_100km'] == pytest.approx(14.0)
    assert november['warnung'] is False

    assert dezember['km_ende'] is None
    assert dezember['kilometer'] is None
    assert dezember['geladene_kwh'] == pytest.approx(45.0)
    assert dezember['verbrauch_kwh_100km'] is None
    assert dezember['warnung'] is True


def test_anbieter_statistik(beispieldaten):
    statistik = calculations.anbieter_statistik(beispieldaten)
    assert [a['anbieter'] for a in statistik] == ['EnBW', 'EVM', 'Lidl', 'Hotel']
    assert statistik[0]['kwh'] == pytest.approx(40.0)
    assert statistik[0]['preis'] == pytest.approx(0.5)
    lidl = next(a for a in statistik if a['anbieter'] == 'Lidl')
    assert lidl['kosten'] == 0.0
    assert lidl['preis'] == 0.0


def test_dashboard_struktur(beispieldaten):
    d = calculations.dashboard(beispieldaten)
    assert set(d) == {'kpis', 'monatsverbrauch', 'monatskosten', 'anbieter'}
    assert len(d['monatsverbrauch']) == 1
    assert d['monatsverbrauch'][0]['monat'] == '2025-11'
    assert d['monatsverbrauch'][0]['verbrauch'] == pytest.approx(14.0)
    assert d['monatsverbrauch'][0]['kilometer'] == 500


def test_monatsverbrauch_mit_kilometern_ohne_ladevorgaenge(beispieldaten):
    beispieldaten.execute(
        "INSERT INTO monats_km (monat, km_start, km_ende) VALUES ('2025-10', 3500, 3986)"
    )
    d = calculations.dashboard(beispieldaten)
    oktober = next(e for e in d['monatsverbrauch'] if e['monat'] == '2025-10')
    assert oktober['verbrauch'] is None
    assert oktober['kilometer'] == 486
    assert d['monatskosten'] == [
        {'monat': '2025-11', 'ac_kosten': pytest.approx(9.0), 'dc_kosten': pytest.approx(20.0)},
        {'monat': '2025-12', 'ac_kosten': 0.0, 'dc_kosten': 0.0},
    ]
