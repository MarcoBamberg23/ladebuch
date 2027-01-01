from fastapi import APIRouter, HTTPException

from ..calculations import monatsuebersicht
from ..db import verbindung
from ..models import MonatsKmEingabe

router = APIRouter(prefix='/api', tags=['monats-km'])


@router.get('/monats-km')
def liste():
    with verbindung() as conn:
        rows = conn.execute('SELECT * FROM monats_km ORDER BY monat').fetchall()
    return [dict(r) for r in rows]


@router.post('/monats-km', status_code=201)
def anlegen(e: MonatsKmEingabe):
    with verbindung() as conn:
        if conn.execute(
            'SELECT 1 FROM monats_km WHERE monat = ?', (e.monat,)
        ).fetchone():
            raise HTTPException(409, f'Für {e.monat} existiert bereits ein Eintrag')
        conn.execute(
            'INSERT INTO monats_km (monat, km_start, km_ende) VALUES (?,?,?)',
            (e.monat, e.km_start, e.km_ende),
        )
    return e


@router.put('/monats-km/{monat}')
def aktualisieren(monat: str, e: MonatsKmEingabe):
    if e.monat != monat:
        raise HTTPException(400, 'Der Monat kann nicht geändert werden')
    with verbindung() as conn:
        cursor = conn.execute(
            'UPDATE monats_km SET km_start = ?, km_ende = ? WHERE monat = ?',
            (e.km_start, e.km_ende, monat),
        )
        if cursor.rowcount == 0:
            raise HTTPException(404, f'Kein Eintrag für {monat} gefunden')
    return e


@router.delete('/monats-km/{monat}', status_code=204)
def loeschen(monat: str):
    with verbindung() as conn:
        cursor = conn.execute('DELETE FROM monats_km WHERE monat = ?', (monat,))
        if cursor.rowcount == 0:
            raise HTTPException(404, f'Kein Eintrag für {monat} gefunden')


@router.get('/monatsuebersicht')
def uebersicht():
    with verbindung() as conn:
        return monatsuebersicht(conn)
