import pytest
from pydantic import ValidationError

from app.models import (
    EinstellungenEingabe,
    LadevorgangEingabe,
    MonatsKmEingabe,
    fehler_text,
)


def gueltiger_vorgang(**kwargs):
    daten = {'datum': '2025-11-05', 'typ': 'DC', 'geladene_kwh': 40.0}
    daten.update(kwargs)
    return LadevorgangEingabe(**daten)


def test_gueltiger_vorgang_mit_std_werten():
    v = gueltiger_vorgang()
    assert v.kosten_eur == 0.0
    assert v.zahlungsart_sonderfall == 'Normal'
    assert v.ort_ladesaeule == ''


def test_end_soc_kleiner_start_soc_unzulaessig():
    with pytest.raises(ValidationError):
        gueltiger_vorgang(start_soc=80, end_soc=20)


def test_end_soc_gleich_start_soc_erlaubt():
    v = gueltiger_vorgang(start_soc=50, end_soc=50)
    assert v.end_soc == 50


def test_keine_oder_negative_kwh_unzulaessig():
    with pytest.raises(ValidationError):
        gueltiger_vorgang(geladene_kwh=0)
    with pytest.raises(ValidationError):
        gueltiger_vorgang(geladene_kwh=-5)


def test_negative_kosten_unzulaessig():
    with pytest.raises(ValidationError):
        gueltiger_vorgang(kosten_eur=-0.01)


def test_negative_ladezeit_unzulaessig():
    with pytest.raises(ValidationError):
        gueltiger_vorgang(ladezeit_min=-1)


def test_soc_ausserhalb_0_bis_100():
    with pytest.raises(ValidationError):
        gueltiger_vorgang(start_soc=101)
    with pytest.raises(ValidationError):
        gueltiger_vorgang(end_soc=-1)


def test_ungueltiger_typ_und_sonderfall():
    with pytest.raises(ValidationError):
        gueltiger_vorgang(typ='XX')
    with pytest.raises(ValidationError):
        gueltiger_vorgang(zahlungsart_sonderfall='Unbekannt')


def test_monats_km_validierung():
    with pytest.raises(ValidationError):
        MonatsKmEingabe(monat='2025-11', km_start=500, km_ende=400)
    with pytest.raises(ValidationError):
        MonatsKmEingabe(monat='2025-13', km_start=0, km_ende=100)
    with pytest.raises(ValidationError):
        MonatsKmEingabe(monat='2025-1', km_start=0, km_ende=100)
    with pytest.raises(ValidationError):
        MonatsKmEingabe(monat='2025-11', km_start=-1, km_ende=100)
    m = MonatsKmEingabe(monat='2025-11', km_start=100, km_ende=100)
    assert m.km_ende == 100


def test_einstellungen_validierung():
    with pytest.raises(ValidationError):
        EinstellungenEingabe(uebernahmedatum='2025-11-03', km_start_uebernahme=-1)
    e = EinstellungenEingabe(uebernahmedatum='2025-11-03', km_start_uebernahme=3986)
    assert e.aktueller_km_stand is None


def test_fehler_text_ist_deutsch():
    with pytest.raises(ValidationError) as exc:
        LadevorgangEingabe(typ='AC', geladene_kwh=10)
    text = fehler_text(exc.value)
    assert 'Datum' in text
    assert 'Pflichtfeld fehlt' in text


def test_fehler_text_fuer_soc_reihenfolge():
    with pytest.raises(ValidationError) as exc:
        gueltiger_vorgang(start_soc=80, end_soc=20)
    assert 'End-SoC' in fehler_text(exc.value)
