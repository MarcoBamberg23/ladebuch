from datetime import date

from fastapi import APIRouter, Body, HTTPException
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel

from ..backup import erstelle_backup, stelle_wieder_her
from ..csv_io import analysiere_csv, export_csv, importiere_csv
from ..db import verbindung

router = APIRouter(prefix='/api', tags=['daten'])


class AnalyseAnfrage(BaseModel):
    content: str


class ImportAnfrage(BaseModel):
    content: str
    mapping: dict[str, str | None]


@router.post('/import/csv/analyse')
def csv_analyse(a: AnalyseAnfrage):
    try:
        return analysiere_csv(a.content)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


@router.post('/import/csv')
def csv_import(a: ImportAnfrage):
    with verbindung() as conn:
        try:
            return importiere_csv(conn, a.content, a.mapping)
        except ValueError as e:
            raise HTTPException(400, str(e)) from e


@router.get('/export/{tabelle}')
def csv_export(tabelle: str):
    with verbindung() as conn:
        try:
            dateiname, text = export_csv(conn, tabelle)
        except ValueError as e:
            raise HTTPException(404, str(e)) from e
    return PlainTextResponse(
        text,
        media_type='text/csv; charset=utf-8',
        headers={'Content-Disposition': f'attachment; filename="{dateiname}"'},
    )


@router.get('/backup')
def backup():
    with verbindung() as conn:
        daten = erstelle_backup(conn)
    dateiname = f'ladebuch-backup-{date.today().isoformat()}.json'
    return JSONResponse(
        daten,
        headers={'Content-Disposition': f'attachment; filename="{dateiname}"'},
    )


@router.post('/backup/restore')
def backup_restore(daten: dict = Body(...)):
    with verbindung() as conn:
        try:
            return stelle_wieder_her(conn, daten)
        except ValueError as e:
            raise HTTPException(400, str(e)) from e
