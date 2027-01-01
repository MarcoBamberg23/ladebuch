import { api } from './api.js';
import { escapeHtml, melde, meldeFehler } from './ui.js';

const el = (id) => document.getElementById(id);

const IMPORT_FELDER = [
  ['datum', 'Datum', true],
  ['ort_ladesaeule', 'Ort / Ladesäule', false],
  ['typ', 'Typ (AC/DC)', true],
  ['anbieter_tarif', 'Anbieter / Tarif', false],
  ['start_soc', 'Start-SoC (%)', false],
  ['end_soc', 'End-SoC (%)', false],
  ['geladene_kwh', 'Geladene kWh', true],
  ['ladezeit_min', 'Ladezeit (Minuten)', false],
  ['kosten_eur', 'Kosten (€)', false],
  ['zahlungsart_sonderfall', 'Zahlungsart / Sonderfall', false],
  ['bemerkungen', 'Bemerkungen', false],
];

let csvContent = null;

export function initEinstellungen() {
  el('stammdaten-form').addEventListener('submit', speichereStammdaten);
  el('csv-datei').addEventListener('change', csvAusgewaehlt);
  el('import-start').addEventListener('click', starteImport);
  el('restore-datei').addEventListener('change', backupWiederherstellen);
}

export async function zeigeEinstellungen() {
  const daten = await api.get('/einstellungen');
  if (daten) {
    el('uebernahmedatum').value = daten.uebernahmedatum;
    el('km_start_uebernahme').value = daten.km_start_uebernahme;
    el('aktueller_km_stand').value = daten.aktueller_km_stand ?? '';
  }
}

async function speichereStammdaten(e) {
  e.preventDefault();
  const daten = {
    uebernahmedatum: el('uebernahmedatum').value,
    km_start_uebernahme: Number(el('km_start_uebernahme').value),
    aktueller_km_stand: el('aktueller_km_stand').value === '' ? null : Number(el('aktueller_km_stand').value),
  };
  if (!daten.uebernahmedatum) {
    melde('Bitte das Übernahmedatum angeben.', 'fehler');
    return;
  }
  try {
    await api.put('/einstellungen', daten);
    melde('Stammdaten gespeichert.');
  } catch (err) {
    meldeFehler(err);
  }
}

async function csvAusgewaehlt(e) {
  const datei = e.target.files[0];
  el('import-ergebnis').innerHTML = '';
  el('import-mapping').innerHTML = '';
  el('import-vorschau').innerHTML = '';
  el('import-start').classList.add('versteckt');
  csvContent = null;
  if (!datei) return;
  csvContent = await datei.text();
  try {
    const analyse = await api.post('/import/csv/analyse', { content: csvContent });
    renderMapping(analyse);
  } catch (err) {
    meldeFehler(err);
  }
}

function renderMapping(analyse) {
  const delimiterText = analyse.delimiter === '\t' ? 'Tabulator' : `„${analyse.delimiter}“`;
  const mappingHtml = IMPORT_FELDER.map(([feld, label, pflicht]) => {
    const optionen = ['<option value="">– nicht importieren –</option>']
      .concat(analyse.spalten.map((s) => {
        const ausgewaehlt = analyse.mapping_vorschlag[feld] === s ? ' selected' : '';
        return `<option value="${escapeHtml(s)}"${ausgewaehlt}>${escapeHtml(s)}</option>`;
      }))
      .join('');
    return `<label>${label}${pflicht ? ' <span class="pflicht">*</span>' : ''}
      <select data-feld="${feld}">${optionen}</select></label>`;
  }).join('');
  el('import-mapping').innerHTML =
    `<p class="hinweis">${analyse.zeilen_gesamt} Datenzeilen erkannt (Trennzeichen: ${delimiterText}). Pflichtfelder sind mit * markiert.</p>
     <div class="import-mapping-grid">${mappingHtml}</div>`;

  const kopf = analyse.spalten.map((s) => `<th>${escapeHtml(s)}</th>`).join('');
  const zeilen = analyse.vorschau
    .map((z) => `<tr>${z.map((w) => `<td>${escapeHtml(w)}</td>`).join('')}</tr>`)
    .join('');
  el('import-vorschau').innerHTML =
    `<h3>Vorschau (erste Zeilen)</h3><table><thead><tr>${kopf}</tr></thead><tbody>${zeilen}</tbody></table>`;
  el('import-start').classList.remove('versteckt');
}

async function starteImport() {
  const mapping = {};
  document.querySelectorAll('#import-mapping select[data-feld]').forEach((s) => {
    mapping[s.dataset.feld] = s.value;
  });
  try {
    const ergebnis = await api.post('/import/csv', { content: csvContent, mapping });
    let html = `<p><strong>${ergebnis.importiert}</strong> Ladevorgänge importiert.</p>`;
    if (ergebnis.fehler.length) {
      html += `<p class="warn-text">${ergebnis.fehler.length} Zeilen wurden nicht importiert:</p>
        <table><thead><tr><th>CSV-Zeile</th><th>Grund</th></tr></thead><tbody>${
          ergebnis.fehler
            .map((f2) => `<tr><td>${f2.zeile}</td><td>${escapeHtml(f2.grund)}</td></tr>`)
            .join('')
        }</tbody></table>`;
    }
    el('import-ergebnis').innerHTML = html;
    melde('Import abgeschlossen.');
  } catch (err) {
    meldeFehler(err);
  }
}

async function backupWiederherstellen(e) {
  const datei = e.target.files[0];
  if (!datei) return;
  if (!confirm('Achtung: Alle vorhandenen Daten werden durch das Backup ersetzt. Fortfahren?')) {
    e.target.value = '';
    return;
  }
  try {
    const daten = JSON.parse(await datei.text());
    const ergebnis = await api.post('/backup/restore', daten);
    melde(
      `Backup wiederhergestellt: ${ergebnis.ladevorgaenge} Ladevorgänge, `
      + `${ergebnis.monats_km} Monats-km, ${ergebnis.einstellungen} Einstellungen.`
    );
  } catch (err) {
    meldeFehler(err instanceof SyntaxError ? new Error('Ungültige JSON-Datei') : err);
  }
  e.target.value = '';
}
