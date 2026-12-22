from fastapi import APIRouter

from .. import calculations
from ..db import verbindung

router = APIRouter(prefix='/api', tags=['dashboard'])


@router.get('/dashboard')
def dashboard_daten():
    with verbindung() as conn:
        return calculations.dashboard(conn)


@router.get('/ladekosten-monatlich')
def ladekosten_monatlich():
    with verbindung() as conn:
        return calculations.monatliche_ladekosten(conn)
