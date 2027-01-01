import pytest
from fastapi.testclient import TestClient

from app.main import app

VORGANG = {
    'datum': '2025-11-05',
    'ort_ladesaeule': 'EnBW A8',
    'typ': 'DC',
    'anbieter_tarif': 'EnBW',
    'start_soc': 20,
    'end_soc': 80,
    'geladene_kwh': 40.0,
    'ladezeit_min': 30,
    'kosten_eur': 20.0,
    'zahlungsart_sonderfall': 'Normal',
    'bemerkungen': '',
}


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('LADEBUCH_DB', str(tmp_path / 'api.db'))
    with TestClient(app) as c:
        yield c


def test_index_wird_ausgeliefert(client):
    antwort = client.get('/')
    assert antwort.status_code == 200
    assert 'Ladebuch' in antwort.text
    assert antwort.headers['cache-control'] == 'no-cache'


def test_statische_dateien_ohne_cache(client):
    antwort = client.get('/static/js/dashboard.js')
    assert antwort.status_code == 200
    assert antwort.headers['cache-control'] == 'no-cache'
    assert 'monat-gruppe' in antwort.text


def test_ladevorgang_ablauf(client):
    antwort = client.post('/api/ladevorgaenge', json=VORGANG)
    assert antwort.status_code == 201
    daten = antwort.json()
    assert daten['preis_pro_kwh'] == pytest.approx(0.5)
    assert daten['ladeleistung_kw'] == pytest.approx(80.0)
    assert daten['jahr'] == 2025
    assert daten['monat'] == '2025-11'
    vid = daten['id']

    assert len(client.get('/api/ladevorgaenge', params={'typ': 'DC'}).json()) == 1
    assert client.get('/api/ladevorgaenge', params={'typ': 'AC'}).json() == []
    assert len(client.get('/api/ladevorgaenge', params={'q': 'EnBW'}).json()) == 1
    assert len(client.get('/api/ladevorgaenge', params={'von': '2025-12-01'}).json()) == 0

    optionen = client.get('/api/ladevorgaenge/optionen').json()
    assert optionen['anbieter'] == ['EnBW']
    assert optionen['orte'] == ['EnBW A8']

    antwort = client.put(f'/api/ladevorgaenge/{vid}', json={**VORGANG, 'kosten_eur': 10.0})
    assert antwort.status_code == 200
    assert antwort.json()['preis_pro_kwh'] == pytest.approx(0.25)

    assert client.delete(f'/api/ladevorgaenge/{vid}').status_code == 204
    assert client.get('/api/ladevorgaenge').json() == []
    assert client.delete(f'/api/ladevorgaenge/{vid}').status_code == 404


def test_validierungsfehler_deutsch(client):
    antwort = client.post(
        '/api/ladevorgaenge', json={**VORGANG, 'start_soc': 90, 'end_soc': 10}
    )
    assert antwort.status_code == 422
    assert 'End-SoC' in antwort.json()['detail']

    antwort = client.post('/api/ladevorgaenge', json={'typ': 'DC', 'geladene_kwh': 10})
    assert antwort.status_code == 422
    assert 'Pflichtfeld fehlt' in antwort.json()['detail']

    antwort = client.post('/api/ladevorgaenge', json={**VORGANG, 'geladene_kwh': -3})
    assert antwort.status_code == 422


def test_stammdaten_und_dashboard(client):
    assert client.get('/api/einstellungen').json() is None
    antwort = client.put('/api/einstellungen', json={
        'uebernahmedatum': '2025-11-03',
        'km_start_uebernahme': 3986,
        'aktueller_km_stand': 4986,
    })
    assert antwort.status_code == 200
    assert antwort.json()['km_start_uebernahme'] == 3986

    client.post('/api/ladevorgaenge', json=VORGANG)
    dashboard = client.get('/api/dashboard').json()
    kpis = dashboard['kpis']
    assert kpis['gefahrene_km'] == 1000
    assert kpis['gewichteter_preis'] == pytest.approx(0.5)
    assert kpis['durchschnittsverbrauch_kwh_100km'] == pytest.approx(4.0)
    assert kpis['akkukapazitaet_kwh'] == pytest.approx(40 / 60 * 100)
    assert kpis['akkukapazitaet_anzahl'] == 1
    assert dashboard['anbieter'][0]['anbieter'] == 'EnBW'

    ladekosten = client.get('/api/ladekosten-monatlich').json()
    assert ladekosten['gesamtsumme']['kosten'] == pytest.approx(20.0)


def test_monats_km_und_warnung(client):
    client.post('/api/ladevorgaenge', json=VORGANG)
    uebersicht = client.get('/api/monatsuebersicht').json()
    assert uebersicht[0]['warnung'] is True

    antwort = client.post(
        '/api/monats-km', json={'monat': '2025-11', 'km_start': 3986, 'km_ende': 4486}
    )
    assert antwort.status_code == 201

    doppel = client.post(
        '/api/monats-km', json={'monat': '2025-11', 'km_start': 1, 'km_ende': 2}
    )
    assert doppel.status_code == 409

    ungueltig = client.post(
        '/api/monats-km', json={'monat': '2025-12', 'km_start': 500, 'km_ende': 400}
    )
    assert ungueltig.status_code == 422

    uebersicht = client.get('/api/monatsuebersicht').json()
    assert uebersicht[0]['warnung'] is False
    assert uebersicht[0]['verbrauch_kwh_100km'] == pytest.approx(8.0)

    antwort = client.put(
        '/api/monats-km/2025-11', json={'monat': '2025-11', 'km_start': 3986, 'km_ende': 4586}
    )
    assert antwort.status_code == 200
    assert client.get('/api/monats-km').json()[0]['km_ende'] == 4586

    assert client.delete('/api/monats-km/2025-11').status_code == 204
    assert client.delete('/api/monats-km/2025-11').status_code == 404


def test_backup_restore_rundlauf(client):
    client.put('/api/einstellungen', json={
        'uebernahmedatum': '2025-11-03', 'km_start_uebernahme': 3986,
    })
    client.post('/api/ladevorgaenge', json=VORGANG)
    client.post('/api/monats-km', json={'monat': '2025-11', 'km_start': 3986, 'km_ende': 4486})

    backup = client.get('/api/backup')
    assert backup.status_code == 200
    assert 'attachment' in backup.headers['content-disposition']
    daten = backup.json()
    assert daten['app'] == 'ladebuch'
    assert len(daten['ladevorgaenge']) == 1
    assert len(daten['monats_km']) == 1

    client.delete('/api/ladevorgaenge/1')
    client.delete('/api/monats-km/2025-11')
    assert client.get('/api/ladevorgaenge').json() == []

    antwort = client.post('/api/backup/restore', json=daten)
    assert antwort.status_code == 200
    assert antwort.json() == {'ladevorgaenge': 1, 'monats_km': 1, 'einstellungen': 1}
    assert len(client.get('/api/ladevorgaenge').json()) == 1
    assert client.get('/api/einstellungen').json()['km_start_uebernahme'] == 3986

    ungueltig = client.post('/api/backup/restore', json={'app': 'fremd'})
    assert ungueltig.status_code == 400


def test_server_beenden_endpunkt(client, monkeypatch):
    from app.routers import server as server_router
    monkeypatch.setattr(server_router, '_prozess_beenden', lambda: None)
    antwort = client.post('/api/server/beenden')
    assert antwort.status_code == 200
    assert 'beendet' in antwort.json()['detail']


def test_csv_import_export_endpunkte(client):
    csv_text = 'Datum;Typ;Geladene kWh;Kosten\n05.11.2025;DC;40;20,00\n'
    analyse = client.post('/api/import/csv/analyse', json={'content': csv_text})
    assert analyse.status_code == 200
    mapping = analyse.json()['mapping_vorschlag']
    assert mapping['datum'] == 'Datum'
    assert mapping['geladene_kwh'] == 'Geladene kWh'

    import_antwort = client.post(
        '/api/import/csv', json={'content': csv_text, 'mapping': mapping}
    )
    assert import_antwort.status_code == 200
    assert import_antwort.json() == {'importiert': 1, 'fehler': []}

    export = client.get('/api/export/ladevorgaenge')
    assert export.status_code == 200
    assert 'attachment' in export.headers['content-disposition']
    assert '40' in export.text

    assert client.get('/api/export/monats-km').status_code == 200
    assert client.get('/api/export/einstellungen').status_code == 200
    assert client.get('/api/export/unbekannt').status_code == 404
