from fastapi import APIRouter

from ..db import verbindung
from ..models import EinstellungenEingabe

router = APIRouter(prefix='/api/einstellungen', tags=['einstellungen'])


@router.get('')
def lesen():
    with verbindung() as conn:
        row = conn.execute('SELECT * FROM einstellungen WHERE id = 1').fetchone()
    return dict(row) if row else None


@router.put('')
def schreiben(e: EinstellungenEingabe):
    with verbindung() as conn:
        conn.execute(
            'INSERT INTO einstellungen (id, uebernahmedatum, km_start_uebernahme,'
            ' aktueller_km_stand) VALUES (1,?,?,?)'
            ' ON CONFLICT(id) DO UPDATE SET'
            ' uebernahmedatum = excluded.uebernahmedatum,'
            ' km_start_uebernahme = excluded.km_start_uebernahme,'
            ' aktueller_km_stand = excluded.aktueller_km_stand',
            (
                e.uebernahmedatum.isoformat(),
                e.km_start_uebernahme,
                e.aktueller_km_stand,
            ),
        )
        row = conn.execute('SELECT * FROM einstellungen WHERE id = 1').fetchone()
    return dict(row)
