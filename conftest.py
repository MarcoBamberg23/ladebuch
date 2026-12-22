import pytest

from app.db import init_db, verbindung

BEISPIEL_LADEVORGAENGE = [
    ('2025-11-05', 'EnBW A8', 'DC', 'EnBW', 20, 80, 40.0, 30, 20.0, 'Normal', ''),
    ('2025-11-12', 'Zuhause', 'AC', 'EVM', 10, 90, 30.0, 180, 9.0, 'Normal', ''),
    ('2025-12-01', 'Lidl', 'DC', 'Lidl', 30, 70, 25.0, 20, 0.0, 'Kostenlos', 'Gratis-Aktion'),
    ('2025-12-15', 'Hotel', 'AC', 'Hotel', 50, 90, 20.0, 120, 0.0, 'Bonus/Coins', 'Coins eingelöst'),
]


@pytest.fixture()
def db(tmp_path, monkeypatch):
    monkeypatch.setenv('LADEBUCH_DB', str(tmp_path / 'test.db'))
    init_db()
    return tmp_path / 'test.db'


@pytest.fixture()
def conn(db):
    with verbindung() as c:
        yield c


@pytest.fixture()
def beispieldaten(conn):
    conn.execute(
        'INSERT INTO einstellungen (id, uebernahmedatum, km_start_uebernahme, aktueller_km_stand)'
        " VALUES (1, '2025-11-03', 3986, 4986)"
    )
    conn.executemany(
        'INSERT INTO ladevorgaenge (datum, ort_ladesaeule, typ, anbieter_tarif, start_soc, end_soc,'
        ' geladene_kwh, ladezeit_min, kosten_eur, zahlungsart_sonderfall, bemerkungen)'
        ' VALUES (?,?,?,?,?,?,?,?,?,?,?)',
        BEISPIEL_LADEVORGAENGE,
    )
    conn.execute(
        "INSERT INTO monats_km (monat, km_start, km_ende) VALUES ('2025-11', 3986, 4486)"
    )
    return conn
