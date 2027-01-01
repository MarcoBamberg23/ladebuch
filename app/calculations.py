from datetime import date


def ladevorgang_dict(row) -> dict:
    d = dict(row)
    kwh = d['geladene_kwh']
    kosten = d['kosten_eur']
    ladezeit = d['ladezeit_min']
    d['preis_pro_kwh'] = (kosten / kwh) if kwh else None
    d['ladeleistung_kw'] = (kwh / (ladezeit / 60)) if ladezeit and ladezeit > 0 else None
    d['jahr'] = int(d['datum'][:4])
    d['monat'] = d['datum'][:7]
    start_soc = d['start_soc']
    end_soc = d['end_soc']
    if start_soc is not None and end_soc is not None and end_soc > start_soc:
        d['geschaetzte_akkukapazitaet_kwh'] = kwh / (end_soc - start_soc) * 100
    else:
        d['geschaetzte_akkukapazitaet_kwh'] = None
    return d


def kpis(conn) -> dict:
    summen = conn.execute(
        """
        SELECT COUNT(*) AS anzahl,
               COALESCE(SUM(geladene_kwh), 0) AS kwh,
               COALESCE(SUM(kosten_eur), 0) AS kosten,
               COALESCE(SUM(CASE WHEN typ = 'AC' THEN geladene_kwh ELSE 0 END), 0) AS ac_kwh,
               COALESCE(SUM(CASE WHEN typ = 'DC' THEN geladene_kwh ELSE 0 END), 0) AS dc_kwh,
               AVG(kosten_eur / geladene_kwh) AS ungewichteter_preis
        FROM ladevorgaenge
        """
    ).fetchone()
    ein = conn.execute('SELECT * FROM einstellungen WHERE id = 1').fetchone()
    max_km_ende = conn.execute('SELECT MAX(km_ende) AS m FROM monats_km').fetchone()['m']
    kapazitaet = conn.execute(
        """
        SELECT SUM(geladene_kwh) AS kwh, SUM(end_soc - start_soc) AS soc_delta,
               COUNT(*) AS anzahl
        FROM ladevorgaenge
        WHERE start_soc IS NOT NULL AND end_soc IS NOT NULL AND end_soc > start_soc
        """
    ).fetchone()

    gefahrene_km = None
    tage = None
    prognose = None
    if ein:
        stand = max(ein['aktueller_km_stand'] or 0, max_km_ende or 0)
        gefahrene_km = stand - ein['km_start_uebernahme']
        tage = (date.today() - date.fromisoformat(ein['uebernahmedatum'])).days
        if tage > 0:
            prognose = gefahrene_km / tage * 365

    kwh = summen['kwh']
    kosten = summen['kosten']
    verbrauch = None
    if gefahrene_km and gefahrene_km > 0 and kwh > 0:
        verbrauch = kwh / gefahrene_km * 100

    return {
        'anzahl_ladevorgaenge': summen['anzahl'],
        'geladene_kwh_gesamt': kwh,
        'ac_kwh': summen['ac_kwh'],
        'dc_kwh': summen['dc_kwh'],
        'ac_anteil_prozent': (summen['ac_kwh'] / kwh * 100) if kwh else None,
        'dc_anteil_prozent': (summen['dc_kwh'] / kwh * 100) if kwh else None,
        'gesamtkosten_eur': kosten,
        'gewichteter_preis': (kosten / kwh) if kwh else None,
        'ungewichteter_preis': summen['ungewichteter_preis'] if summen['anzahl'] else None,
        'akkukapazitaet_kwh': (
            kapazitaet['kwh'] / kapazitaet['soc_delta'] * 100
            if kapazitaet['soc_delta']
            else None
        ),
        'akkukapazitaet_anzahl': kapazitaet['anzahl'],
        'gefahrene_km': gefahrene_km,
        'durchschnittsverbrauch_kwh_100km': verbrauch,
        'tage_seit_uebernahme': tage,
        'prognose_km_pro_jahr': prognose,
        'uebernahmedatum': ein['uebernahmedatum'] if ein else None,
        'km_start_uebernahme': ein['km_start_uebernahme'] if ein else None,
        'aktueller_km_stand': ein['aktueller_km_stand'] if ein else None,
    }


def _neu(kwh=0.0, kosten=0.0, anzahl=0) -> dict:
    return {
        'kwh': kwh,
        'kosten': kosten,
        'anzahl': anzahl,
        'preis': (kosten / kwh) if kwh else None,
    }


def _addiere(*zellen) -> dict:
    kwh = sum(z['kwh'] for z in zellen if z)
    kosten = sum(z['kosten'] for z in zellen if z)
    anzahl = sum(z['anzahl'] for z in zellen if z)
    return _neu(kwh, kosten, anzahl)


def monatliche_ladekosten(conn) -> dict:
    rows = conn.execute(
        """
        SELECT substr(datum, 1, 4) AS jahr, substr(datum, 1, 7) AS monat, typ,
               SUM(geladene_kwh) AS kwh, SUM(kosten_eur) AS kosten, COUNT(*) AS anzahl
        FROM ladevorgaenge
        GROUP BY jahr, monat, typ
        ORDER BY jahr, monat, typ
        """
    ).fetchall()

    jahre_map = {}
    for r in rows:
        monate = jahre_map.setdefault(r['jahr'], {})
        eintrag = monate.setdefault(r['monat'], {'monat': r['monat'], 'AC': None, 'DC': None})
        eintrag[r['typ']] = _neu(r['kwh'], r['kosten'], r['anzahl'])

    jahre = []
    gesammelte_zellen = []
    for jahr in sorted(jahre_map):
        monate = []
        for monat in sorted(jahre_map[jahr]):
            eintrag = jahre_map[jahr][monat]
            eintrag['gesamt'] = _addiere(eintrag['AC'], eintrag['DC'])
            monate.append(eintrag)
        ac_gesamt = _addiere(*[m['AC'] for m in monate])
        dc_gesamt = _addiere(*[m['DC'] for m in monate])
        jahr_gesamt = _addiere(ac_gesamt, dc_gesamt)
        jahre.append({
            'jahr': int(jahr),
            'monate': monate,
            'ac_gesamt': ac_gesamt,
            'dc_gesamt': dc_gesamt,
            'jahr_gesamt': jahr_gesamt,
        })
        gesammelte_zellen.append(jahr_gesamt)

    return {'jahre': jahre, 'gesamtsumme': _addiere(*gesammelte_zellen)}


def monatsuebersicht(conn) -> list:
    lade_monate = {
        r['monat']: r
        for r in conn.execute(
            """
            SELECT substr(datum, 1, 7) AS monat,
                   SUM(geladene_kwh) AS kwh, SUM(kosten_eur) AS kosten, COUNT(*) AS anzahl
            FROM ladevorgaenge GROUP BY monat
            """
        ).fetchall()
    }
    km_monate = {
        r['monat']: r
        for r in conn.execute('SELECT * FROM monats_km').fetchall()
    }

    eintraege = []
    for monat in sorted(set(lade_monate) | set(km_monate)):
        lade = lade_monate.get(monat)
        km = km_monate.get(monat)
        anzahl = lade['anzahl'] if lade else 0
        kwh = lade['kwh'] if lade else 0.0
        kosten = lade['kosten'] if lade else 0.0
        km_start = km['km_start'] if km else None
        km_ende = km['km_ende'] if km else None
        kilometer = (km_ende - km_start) if (km_start is not None and km_ende is not None) else None
        verbrauch = None
        if kilometer and kilometer > 0 and anzahl > 0:
            verbrauch = kwh / kilometer * 100
        eintraege.append({
            'monat': monat,
            'km_start': km_start,
            'km_ende': km_ende,
            'kilometer': kilometer,
            'geladene_kwh': kwh if anzahl else None,
            'kosten_eur': kosten if anzahl else None,
            'gewichteter_preis': (kosten / kwh) if kwh else None,
            'verbrauch_kwh_100km': verbrauch,
            'anzahl_ladevorgaenge': anzahl,
            'warnung': anzahl > 0 and km is None,
        })
    return eintraege


def anbieter_statistik(conn) -> list:
    rows = conn.execute(
        """
        SELECT anbieter_tarif,
               SUM(geladene_kwh) AS kwh, SUM(kosten_eur) AS kosten, COUNT(*) AS anzahl
        FROM ladevorgaenge
        GROUP BY anbieter_tarif
        ORDER BY kwh DESC
        """
    ).fetchall()
    return [
        {
            'anbieter': r['anbieter_tarif'] or '(ohne Angabe)',
            'kwh': r['kwh'],
            'kosten': r['kosten'],
            'anzahl': r['anzahl'],
            'preis': (r['kosten'] / r['kwh']) if r['kwh'] else None,
        }
        for r in rows
    ]


def dashboard(conn) -> dict:
    uebersicht = monatsuebersicht(conn)
    verbrauch_reihe = [
        {
            'monat': e['monat'],
            'verbrauch': e['verbrauch_kwh_100km'],
            'kilometer': e['kilometer'],
        }
        for e in uebersicht
        if e['verbrauch_kwh_100km'] is not None or (e['kilometer'] or 0) > 0
    ]

    kosten_map = {}
    for r in conn.execute(
        """
        SELECT substr(datum, 1, 7) AS monat, typ, SUM(kosten_eur) AS kosten
        FROM ladevorgaenge GROUP BY monat, typ ORDER BY monat
        """
    ).fetchall():
        eintrag = kosten_map.setdefault(
            r['monat'], {'monat': r['monat'], 'ac_kosten': 0.0, 'dc_kosten': 0.0}
        )
        if r['typ'] == 'AC':
            eintrag['ac_kosten'] = r['kosten']
        else:
            eintrag['dc_kosten'] = r['kosten']

    return {
        'kpis': kpis(conn),
        'monatsverbrauch': verbrauch_reihe,
        'monatskosten': [kosten_map[m] for m in sorted(kosten_map)],
        'anbieter': anbieter_statistik(conn),
    }
