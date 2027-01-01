# ⚡ Ladebuch

Eigenständige, **vollständig lokale** Web-Anwendung zur Erfassung, Verwaltung und Auswertung von
E-Auto-Ladevorgängen und Verbrauchsdaten. Sie ersetzt eine Google-Sheets-Arbeitsmappe
(„Verbrauch und Ladehistorie V2“, „Allgemeine Werte“, „Ladekosten Monatlich“, „Monate“) –
ohne Cloud, alle Daten bleiben auf dem eigenen Rechner.

## Funktionen

- **Dashboard:** KPI-Karten (gefahrene km, geladene kWh mit AC/DC-Aufteilung, Gesamtkosten,
  gewichteter Ø-Preis als Hauptmetrik, Ø-Verbrauch, Laufleistungs-Prognose, geschätzte
  Akkukapazität) plus drei interaktive Diagramme (Verbrauchslinie kombiniert mit gefahrenen
  Kilometern auf zweiter Achse, gestapelte Kosten AC/DC, Anbieter-Donut),
  Anbieter-Statistik und monatliche Ladekosten mit Zwischensummen.
- **Ladehistorie:** durchsuch- und filterbare Tabelle (Zeitraum, AC/DC, Anbieter, Sonderfall,
  Freitext) mit Bearbeiten und Löschen. Sonderbuchungen (Kostenlos, Bonus/Coins, Gutschrift)
  sind mit Badges markiert.
- **Neuer Ladevorgang:** Schnelleingabe mit Standardwerten (heutiges Datum), Autocomplete für
  Ort und Anbieter sowie Live-Vorschau von €/kWh und Ø-Ladeleistung.
- **Monats- & Kilometerpflege:** monatliche km-Stände pflegen (km Start wird aus dem Vormonat
  vorgeschlagen) und Monatsübersicht Verbrauch inkl. Warnung, wenn Ladevorgänge ohne
  km-Endstand existieren.
- **Einstellungen & Daten:** Fahrzeug-Stammdaten, CSV-Import mit Mapping-Vorschau,
  CSV-Export aller Tabellen, JSON-Backup und -Wiederherstellung.

Alle Oberflächentexte sind Deutsch, Zahlen werden nach `de-DE` formatiert
(z. B. `3.735,63 kWh`, `0,408 €/kWh`).

## Voraussetzungen

- Python 3.11 oder neuer

## Start

```bash
python start.py
```

Das Skript legt beim ersten Mal eine virtuelle Umgebung (`.venv`) an, installiert die
Abhängigkeiten, startet den Server auf **http://127.0.0.1:8000** (nur lokal erreichbar) und
öffnet den Browser. Beenden mit `Strg+C`.

## Per Doppelklick starten

- **macOS:** Doppelklick auf **`start-mac.command`**. Öffnet macOS die Datei nicht direkt
  (Gatekeeper-Hinweis), einmal **Rechtsklick → „Öffnen“** wählen. Falls die Datei nach dem
  Entpacken nicht ausführbar ist, im Terminal im Projektordner einmalig
  `chmod +x start-mac.command` ausführen.
- **Windows:** Doppelklick auf **`start-windows.bat`**.

Beide Skripte wechseln automatisch in den Projektordner, richten beim ersten Mal die
Umgebung ein und öffnen den Browser. Vorausgesetzt ist installiertes Python 3.
Gestoppt wird mit `Strg+C` im Terminal-Fenster; danach lässt sich das Fenster schließen.

## Als echte macOS-App (optional, mit Dock-Icon)

1. Einmalig **`macOS-App-erstellen.command`** per Doppelklick ausführen (alternativ im Terminal:
   `bash macOS-App-erstellen.command`).
2. Im Projektordner erscheinen **`Ladebuch.app`** und **`Ladebuch beenden.app`** – beide bei
   Bedarf ins Dock ziehen.

**Ladebuch.app** startet die Anwendung per Doppelklick **ohne Terminal-Fenster** und öffnet den
Browser (mit ⚡-Icon). Läuft der Server bereits, öffnet ein erneuter Start nur den Browser.
**Ladebuch beenden.app** stoppt den Server wieder – ebenfalls ohne Terminal. Der erste Start kann
1–2 Minuten dauern; bei Problemen öffnet sich automatisch die Log-Datei `/tmp/ladebuch-app.log`.
Wer lieber mit Terminal arbeitet, nutzt weiterhin `start-mac.command` (Beenden mit `Strg+C`).

Updates und diese App-Erstellung verändern **`data/ladebuch.db` nicht** – deine
gespeicherten Werte bleiben erhalten. Trotz allem: regelmäßig ein JSON-Backup anlegen.

**Kein ⚡-Icon sichtbar?** Das Icon liegt als fertige Datei `assets/ladebuch-icon.icns` bei und
wird vom Generator nur noch kopiert (keine Umwandlung mehr nötig). Meist hilft es, die Icon-Caches
neu laden zu lassen: im Terminal `killall Dock Finder` ausführen (Dock und Finder starten
automatisch neu). Prüfen, ob das Icon in der App angekommen ist:
`ls -l Ladebuch.app/Contents/Resources/icon.icns` – fehlt die Datei, nach einem `git pull` den
Generator einfach erneut ausführen.

## Manueller Start

```bash
python -m venv .venv
. .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

## Datenhaltung

- Alle Daten liegen in **`data/ladebuch.db`** (SQLite). Der Ordner wird beim ersten Start
  automatisch angelegt und ist nicht versioniert (`.gitignore`).
- Berechnete Felder (`preis_pro_kwh`, `ladeleistung_kw`, `jahr`, `monat`) und sämtliche
  KPIs/Aggregate werden **live berechnet** und nicht gespeichert.
- Regelmäßig **JSON-Backup** über „Einstellungen & Daten“ erstellen. Die Wiederherstellung
  ersetzt alle vorhandenen Daten.

## CSV-Import

1. Unter „Einstellungen & Daten → CSV-Import“ die Datei auswählen.
2. Die Spalten werden automatisch erkannt (Datum, Typ, kWh sind Pflichtfelder) und können
   über Dropdowns angepasst werden. Eine Vorschau zeigt die ersten Zeilen.
3. „Importieren“ übernimmt alle gültigen Zeilen; fehlerhafte Zeilen werden mit Zeilennummer
   und Grund aufgelistet und übersprungen.

Unterstützte Formate:

- **Datum:** `JJJJ-MM-TT`, `TT.MM.JJJJ`, `TT.MM.JJ`
- **Zahlen:** deutsch (`1.234,56`) und englisch (`1,234.56`); `- €`, `€` und leere
  Kostenfelder werden als `0,00 €` gespeichert
- **Typ:** alles, was mit `AC` oder `DC` beginnt
- **Sonderfall:** Texte mit „kostenlos“, „Bonus“/„Coins“ oder „Gutschrift“ werden automatisch
  zugeordnet
- Leere Zeilen (auch am Dateiende) werden ignoriert; Trennzeichen `;`, `,`, Tab oder `|`
  werden automatisch erkannt

## CSV-Export

Alle Tabellen werden mit **Semikolon** als Trennzeichen und **Dezimalkomma** exportiert,
sodass sie sich direkt in deutscher Excel-Umgebung öffnen lassen.

## Tests

```bash
pip install pytest httpx
pytest
```

Getestet werden Berechnungslogik (KPIs, Monatsaggregate, Warnungen), Eingabevalidierungen,
CSV-Import/-Export sowie die API inkl. Backup/Restore-Rundlauf.

## Projektstruktur

```
├── start.py                  # Startskript (venv, Server, Browser)
├── requirements.txt
├── app/
│   ├── main.py               # FastAPI-App, statische Auslieferung
│   ├── db.py                 # SQLite-Schema und Hilfsfunktionen
│   ├── models.py             # Pydantic-Modelle, Validierung, deutsche Fehlertexte
│   ├── calculations.py       # KPIs, Monatsaggregate, Verbrauchslogik
│   ├── csv_io.py             # CSV-Import (Mapping) und -Export
│   ├── backup.py             # JSON-Backup / Restore
│   └── routers/              # API-Endpunkte (Ladevorgänge, Monats-km, …)
├── static/
│   ├── index.html            # fünf Tabs
│   ├── css/style.css
│   ├── js/                   # Frontend-Module (kein Build-Schritt)
│   └── vendor/               # Chart.js 4.4.1, lokal gebündelt (MIT, siehe Lizenzdatei)
├── data/                     # zur Laufzeit: ladebuch.db (nicht versioniert)
└── tests/
```

## Hinweise

- **Geschätzte Akkukapazität:** Über alle Ladevorgänge mit Start-/End-SoC wird
  `Summe(geladene kWh) ÷ Summe(SoC-Differenz) × 100` gerechnet. Das ist eine theoretische
  Größe ohne Ladeverluste und wird mit zunehmender Datenmenge genauer.
- Die App bindet bewusst nur an `127.0.0.1`; es gibt keine Cloud-Anbindung und keine
  externen Aufrufe zur Laufzeit (Chart.js liegt lokal bei).
- Chart.js 4.4.1 steht unter der MIT-Lizenz, siehe `static/vendor/CHARTJS-LIZENZ.md`.
