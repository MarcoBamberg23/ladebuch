from datetime import datetime

from pydantic import ValidationError

from .csv_io import FELDER
from .db import ladevorgang_einfuegen
from .models import (
    EinstellungenEingabe,
    LadevorgangEingabe,
    MonatsKmEingabe,
    fehler_text,
)


def erstelle_backup(conn) -> dict:
    ein = conn.execute('SELECT * FROM einstellungen WHERE id = 1').fetchone()
    return {
        'app': 'ladebuch',
        'version': 1,
        'exportiert_am': datetime.now().isoformat(timespec='seconds'),
        'einstellungen': dict(ein) if ein else None,
        'ladevorgaenge': [
            dict(r) for r in conn.execute('SELECT * FROM ladevorgaenge ORDER BY id').fetchall()
        ],
        'monats_km': [
            dict(r) for r in conn.execute('SELECT * FROM monats_km ORDER BY monat').fetchall()
        ],
    }


def stelle_wieder_her(conn, daten: dict) -> dict:
    if not isinstance(daten, dict) or daten.get('app') != 'ladebuch':
        raise ValueError('Ungültige Backup-Datei: Kennung "app: ladebuch" fehlt.')

    roh_ladevorgaenge = daten.get('ladevorgaenge') or []
    roh_monats_km = daten.get('monats_km') or []
    roh_einstellungen = daten.get('einstellungen')

    ladevorgaenge = []
    for i, roh in enumerate(roh_ladevorgaenge, start=1):
        try:
            ladevorgaenge.append(LadevorgangEingabe(**{f: roh.get(f) for f in FELDER}))
        except ValidationError as e:
            raise ValueError(f'Ladevorgang {i}: {fehler_text(e)}') from e
        except AttributeError as e:
            raise ValueError(f'Ladevorgang {i}: ungültiger Datensatz') from e

    monats_km = []
    for i, roh in enumerate(roh_monats_km, start=1):
        try:
            monats_km.append(MonatsKmEingabe(**roh))
        except ValidationError as e:
            raise ValueError(f'monats_km {i}: {fehler_text(e)}') from e
        except AttributeError as e:
            raise ValueError(f'monats_km {i}: ungültiger Datensatz') from e

    einstellungen = None
    if roh_einstellungen:
        try:
            einstellungen = EinstellungenEingabe(**{
                k: roh_einstellungen.get(k)
                for k in ('uebernahmedatum', 'km_start_uebernahme', 'aktueller_km_stand')
            })
        except ValidationError as e:
            raise ValueError(f'Einstellungen: {fehler_text(e)}') from e
        except AttributeError as e:
            raise ValueError('Einstellungen: ungültiger Datensatz') from e

    conn.execute('DELETE FROM ladevorgaenge')
    conn.execute('DELETE FROM monats_km')
    conn.execute('DELETE FROM einstellungen')

    for v in ladevorgaenge:
        ladevorgang_einfuegen(conn, v)
    for m in monats_km:
        conn.execute(
            'INSERT INTO monats_km (monat, km_start, km_ende) VALUES (?,?,?)',
            (m.monat, m.km_start, m.km_ende),
        )
    if einstellungen:
        conn.execute(
            'INSERT INTO einstellungen (id, uebernahmedatum, km_start_uebernahme,'
            ' aktueller_km_stand) VALUES (1,?,?,?)',
            (
                einstellungen.uebernahmedatum.isoformat(),
                einstellungen.km_start_uebernahme,
                einstellungen.aktueller_km_stand,
            ),
        )

    return {
        'ladevorgaenge': len(ladevorgaenge),
        'monats_km': len(monats_km),
        'einstellungen': 1 if einstellungen else 0,
    }
