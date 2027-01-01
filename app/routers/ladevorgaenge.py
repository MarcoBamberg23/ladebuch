from fastapi import APIRouter, HTTPException

from ..calculations import ladevorgang_dict
from ..db import verbindung, ladevorgang_aktualisieren, ladevorgang_einfuegen
from ..models import LadevorgangEingabe

router = APIRouter(prefix='/api/ladevorgaenge', tags=['ladevorgaenge'])


@router.get('')
def liste(
    von: str | None = None,
    bis: str | None = None,
    typ: str | None = None,
    anbieter: str | None = None,
    sonderfall: str | None = None,
    q: str | None = None,
):
    sql = 'SELECT * FROM ladevorgaenge WHERE 1=1'
    params: list = []
    if von:
        sql += ' AND datum >= ?'
        params.append(von)
    if bis:
        sql += ' AND datum <= ?'
        params.append(bis)
    if typ:
        sql += ' AND typ = ?'
        params.append(typ)
    if anbieter:
        sql += ' AND anbieter_tarif = ?'
        params.append(anbieter)
    if sonderfall:
        sql += ' AND zahlungsart_sonderfall = ?'
        params.append(sonderfall)
    if q:
        sql += ' AND (ort_ladesaeule LIKE ? OR anbieter_tarif LIKE ? OR bemerkungen LIKE ?)'
        like = f'%{q}%'
        params.extend([like, like, like])
    sql += ' ORDER BY datum DESC, id DESC'

    with verbindung() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [ladevorgang_dict(r) for r in rows]


@router.get('/optionen')
def optionen():
    with verbindung() as conn:
        anbieter = [
            r[0] for r in conn.execute(
                "SELECT DISTINCT anbieter_tarif FROM ladevorgaenge"
                " WHERE anbieter_tarif <> '' ORDER BY anbieter_tarif"
            ).fetchall()
        ]
        orte = [
            r[0] for r in conn.execute(
                "SELECT DISTINCT ort_ladesaeule FROM ladevorgaenge"
                " WHERE ort_ladesaeule <> '' ORDER BY ort_ladesaeule"
            ).fetchall()
        ]
    return {'anbieter': anbieter, 'orte': orte}


@router.post('', status_code=201)
def anlegen(v: LadevorgangEingabe):
    with verbindung() as conn:
        vorgang_id = ladevorgang_einfuegen(conn, v)
        row = conn.execute(
            'SELECT * FROM ladevorgaenge WHERE id = ?', (vorgang_id,)
        ).fetchone()
    return ladevorgang_dict(row)


@router.put('/{vorgang_id}')
def aktualisieren(vorgang_id: int, v: LadevorgangEingabe):
    with verbindung() as conn:
        if not conn.execute(
            'SELECT 1 FROM ladevorgaenge WHERE id = ?', (vorgang_id,)
        ).fetchone():
            raise HTTPException(404, 'Ladevorgang nicht gefunden')
        ladevorgang_aktualisieren(conn, vorgang_id, v)
        row = conn.execute(
            'SELECT * FROM ladevorgaenge WHERE id = ?', (vorgang_id,)
        ).fetchone()
    return ladevorgang_dict(row)


@router.delete('/{vorgang_id}', status_code=204)
def loeschen(vorgang_id: int):
    with verbindung() as conn:
        cursor = conn.execute('DELETE FROM ladevorgaenge WHERE id = ?', (vorgang_id,))
        if cursor.rowcount == 0:
            raise HTTPException(404, 'Ladevorgang nicht gefunden')
