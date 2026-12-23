from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

Typ = Literal['AC', 'DC']
Sonderfall = Literal['Normal', 'Kostenlos', 'Bonus/Coins', 'Gutschrift']

SONDERFAELLE = ['Normal', 'Kostenlos', 'Bonus/Coins', 'Gutschrift']

FELD_NAMEN = {
    'datum': 'Datum',
    'ort_ladesaeule': 'Ort/Ladesäule',
    'typ': 'Typ',
    'anbieter_tarif': 'Anbieter/Tarif',
    'start_soc': 'Start-SoC',
    'end_soc': 'End-SoC',
    'geladene_kwh': 'Geladene kWh',
    'ladezeit_min': 'Ladezeit',
    'kosten_eur': 'Kosten',
    'zahlungsart_sonderfall': 'Zahlungsart/Sonderfall',
    'bemerkungen': 'Bemerkungen',
    'monat': 'Monat',
    'km_start': 'km Start',
    'km_ende': 'km Ende',
    'uebernahmedatum': 'Übernahmedatum',
    'km_start_uebernahme': 'km-Stand bei Übernahme',
    'aktueller_km_stand': 'Aktueller km-Stand',
    'content': 'CSV-Inhalt',
    'mapping': 'Mapping',
}


def fehler_text(exc) -> str:
    texte = []
    for e in exc.errors():
        loc = e['loc']
        feld = FELD_NAMEN.get(str(loc[-1]), str(loc[-1])) if loc else 'Eingabe'
        typ = e['type']
        ctx = e.get('ctx', {})
        msg = e['msg']
        if typ == 'missing':
            msg = 'Pflichtfeld fehlt'
        elif typ == 'greater_than':
            msg = f"Muss größer als {ctx.get('gt')} sein"
        elif typ == 'greater_than_equal':
            msg = f"Muss mindestens {ctx.get('ge')} sein"
        elif typ == 'less_than':
            msg = f"Muss kleiner als {ctx.get('lt')} sein"
        elif typ == 'less_than_equal':
            msg = f"Muss höchstens {ctx.get('le')} sein"
        elif typ == 'value_error':
            msg = msg.replace('Value error, ', '')
        elif typ in ('string_pattern_mismatch', 'string_pattern'):
            msg = 'Ungültiges Format (JJJJ-MM erwartet)'
        elif typ == 'literal_error':
            msg = 'Ungültiger Wert (erlaubt: AC/DC bzw. die vorgesehenen Sonderfälle)'
        elif typ in ('date_parsing', 'date_from_iso_format', 'datetime_parsing'):
            msg = 'Ungültiges Datum (JJJJ-MM-TT erwartet)'
        elif typ == 'int_parsing':
            msg = 'Ganze Zahl erwartet'
        elif typ == 'float_parsing':
            msg = 'Zahl erwartet'
        texte.append(f'{feld}: {msg}')
    return '; '.join(texte) if texte else 'Ungültige Eingabe'


class LadevorgangEingabe(BaseModel):
    datum: date
    ort_ladesaeule: str = ''
    typ: Typ
    anbieter_tarif: str = ''
    start_soc: Optional[float] = Field(default=None, ge=0, le=100)
    end_soc: Optional[float] = Field(default=None, ge=0, le=100)
    geladene_kwh: float = Field(gt=0)
    ladezeit_min: Optional[float] = Field(default=None, ge=0)
    kosten_eur: float = Field(default=0, ge=0)
    zahlungsart_sonderfall: Sonderfall = 'Normal'
    bemerkungen: str = ''

    @model_validator(mode='after')
    def soc_reihenfolge_pruefen(self):
        if (
            self.start_soc is not None
            and self.end_soc is not None
            and self.end_soc < self.start_soc
        ):
            raise ValueError('End-SoC muss größer oder gleich Start-SoC sein')
        return self


class MonatsKmEingabe(BaseModel):
    monat: str = Field(pattern=r'^\d{4}-\d{2}$')
    km_start: int = Field(ge=0)
    km_ende: int = Field(ge=0)

    @field_validator('monat')
    @classmethod
    def monat_gueltig(cls, wert: str) -> str:
        _, monat = wert.split('-')
        if not 1 <= int(monat) <= 12:
            raise ValueError('Monat muss zwischen 01 und 12 liegen')
        return wert

    @model_validator(mode='after')
    def km_reihenfolge_pruefen(self):
        if self.km_ende < self.km_start:
            raise ValueError('km_ende muss größer oder gleich km_start sein')
        return self


class EinstellungenEingabe(BaseModel):
    uebernahmedatum: date
    km_start_uebernahme: int = Field(ge=0)
    aktueller_km_stand: Optional[int] = Field(default=None, ge=0)
