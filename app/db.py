import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

STANDARD_PFAD = Path(__file__).resolve().parent.parent / 'data' / 'ladebuch.db'

SCHEMA = """
CREATE TABLE IF NOT EXISTS einstellungen (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    uebernahmedatum TEXT NOT NULL,
    km_start_uebernahme INTEGER NOT NULL CHECK (km_start_uebernahme >= 0),
    aktueller_km_stand INTEGER CHECK (aktueller_km_stand IS NULL OR aktueller_km_stand >= 0)
);

CREATE TABLE IF NOT EXISTS ladevorgaenge (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    datum TEXT NOT NULL,
    ort_ladesaeule TEXT NOT NULL DEFAULT '',
    typ TEXT NOT NULL CHECK (typ IN ('AC', 'DC')),
    anbieter_tarif TEXT NOT NULL DEFAULT '',
    start_soc REAL CHECK (start_soc IS NULL OR (start_soc >= 0 AND start_soc <= 100)),
    end_soc REAL CHECK (end_soc IS NULL OR (end_soc >= 0 AND end_soc <= 100)),
    geladene_kwh REAL NOT NULL CHECK (geladene_kwh > 0),
    ladezeit_min REAL CHECK (ladezeit_min IS NULL OR ladezeit_min >= 0),
    kosten_eur REAL NOT NULL DEFAULT 0 CHECK (kosten_eur >= 0),
    zahlungsart_sonderfall TEXT NOT NULL DEFAULT 'Normal'
        CHECK (zahlungsart_sonderfall IN ('Normal', 'Kostenlos', 'Bonus/Coins', 'Gutschrift')),
    bemerkungen TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_ladevorgaenge_datum ON ladevorgaenge (datum);

CREATE TABLE IF NOT EXISTS monats_km (
    monat TEXT PRIMARY KEY,
    km_start INTEGER NOT NULL CHECK (km_start >= 0),
    km_ende INTEGER NOT NULL CHECK (km_ende >= 0),
    CHECK (km_ende >= km_start)
);
"""

LADEVORGANG_SPALTEN = [
    'datum', 'ort_ladesaeule', 'typ', 'anbieter_tarif', 'start_soc', 'end_soc',
    'geladene_kwh', 'ladezeit_min', 'kosten_eur', 'zahlungsart_sonderfall', 'bemerkungen',
]


def db_pfad() -> Path:
    return Path(os.environ.get('LADEBUCH_DB', str(STANDARD_PFAD)))


@contextmanager
def verbindung():
    pfad = db_pfad()
    pfad.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(pfad)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with verbindung() as conn:
        conn.executescript(SCHEMA)


def ladevorgang_werte(v):
    return (
        v.datum.isoformat(), v.ort_ladesaeule, v.typ, v.anbieter_tarif,
        v.start_soc, v.end_soc, v.geladene_kwh, v.ladezeit_min,
        v.kosten_eur, v.zahlungsart_sonderfall, v.bemerkungen,
    )


def ladevorgang_einfuegen(conn, v):
    cursor = conn.execute(
        'INSERT INTO ladevorgaenge (datum, ort_ladesaeule, typ, anbieter_tarif, start_soc, end_soc,'
        ' geladene_kwh, ladezeit_min, kosten_eur, zahlungsart_sonderfall, bemerkungen)'
        ' VALUES (?,?,?,?,?,?,?,?,?,?,?)',
        ladevorgang_werte(v),
    )
    return cursor.lastrowid


def ladevorgang_aktualisieren(conn, vorgang_id, v):
    conn.execute(
        'UPDATE ladevorgaenge SET datum=?, ort_ladesaeule=?, typ=?, anbieter_tarif=?, start_soc=?,'
        ' end_soc=?, geladene_kwh=?, ladezeit_min=?, kosten_eur=?, zahlungsart_sonderfall=?,'
        ' bemerkungen=? WHERE id=?',
        ladevorgang_werte(v) + (vorgang_id,),
    )
