import { api } from './api.js';
import * as f from './format.js';
import { escapeHtml, melde, meldeFehler } from './ui.js';

let bearbeitungsId = null;

const el = (id) => document.getElementById(id);

function zahlOderNull(id) {
  const wert = el(id).value.trim();
  return wert === '' ? null : Number(wert);
}

export function initEingabe() {
  el('eingabe-form').addEventListener('submit', speichere);
  el('eingabe-abbrechen').addEventListener('click', () => setzeZurueck());
  ['geladene_kwh', 'kosten_eur', 'ladezeit_min'].forEach((id) => {
    el(id).addEventListener('input', aktualisiereVorschau);
  });
  setzeZurueck();
}

export async function zeigeEingabe() {
  const optionen = await api.get('/ladevorgaenge/optionen');
  el('datalist-orte').innerHTML = optionen.orte
    .map((o) => `<option value="${escapeHtml(o)}"></option>`)
    .join('');
  el('datalist-anbieter').innerHTML = optionen.anbieter
    .map((a) => `<option value="${escapeHtml(a)}"></option>`)
    .join('');
  if (!bearbeitungsId) el('datum').value = f.heuteISO();
  aktualisiereVorschau();
}

export function starteBearbeitung(v) {
  bearbeitungsId = v.id;
  el('datum').value = v.datum;
  el('ort_ladesaeule').value = v.ort_ladesaeule;
  el('typ').value = v.typ;
  el('anbieter_tarif').value = v.anbieter_tarif;
  el('start_soc').value = v.start_soc ?? '';
  el('end_soc').value = v.end_soc ?? '';
  el('geladene_kwh').value = v.geladene_kwh;
  el('ladezeit_min').value = v.ladezeit_min ?? '';
  el('kosten_eur').value = v.kosten_eur;
  el('zahlungsart_sonderfall').value = v.zahlungsart_sonderfall;
  el('bemerkungen').value = v.bemerkungen;
  el('eingabe-titel').textContent = `Ladevorgang #${v.id} bearbeiten`;
  el('eingabe-abbrechen').classList.remove('versteckt');
  aktualisiereVorschau();
}

function aktualisiereVorschau() {
  const kwh = zahlOderNull('geladene_kwh');
  const kosten = zahlOderNull('kosten_eur') ?? 0;
  const ladezeit = zahlOderNull('ladezeit_min');
  const preis = kwh > 0 ? kosten / kwh : null;
  const leistung = kwh > 0 && ladezeit > 0 ? kwh / (ladezeit / 60) : null;
  el('live-vorschau').innerHTML = [
    `<span>Preis pro kWh: <strong>${f.fmtPreis(preis)}</strong></span>`,
    `<span>Ø Ladeleistung: <strong>${f.fmtKw(leistung)}</strong></span>`,
  ].join('');
}

function validiere(d) {
  if (!d.datum) return 'Bitte ein Datum angeben.';
  if (d.geladene_kwh === null || Number.isNaN(d.geladene_kwh) || d.geladene_kwh <= 0) {
    return 'Geladene kWh muss eine Zahl größer als 0 sein.';
  }
  if (d.kosten_eur < 0) return 'Kosten dürfen nicht negativ sein.';
  if (d.ladezeit_min !== null && d.ladezeit_min < 0) return 'Ladezeit darf nicht negativ sein.';
  for (const [feld, name] of [['start_soc', 'Start-SoC'], ['end_soc', 'End-SoC']]) {
    const wert = d[feld];
    if (wert !== null && (Number.isNaN(wert) || wert < 0 || wert > 100)) {
      return `${name} muss zwischen 0 und 100 liegen.`;
    }
  }
  if (d.start_soc !== null && d.end_soc !== null && d.end_soc < d.start_soc) {
    return 'End-SoC muss größer oder gleich Start-SoC sein.';
  }
  return null;
}

async function speichere(e) {
  e.preventDefault();
  const daten = {
    datum: el('datum').value,
    ort_ladesaeule: el('ort_ladesaeule').value.trim(),
    typ: el('typ').value,
    anbieter_tarif: el('anbieter_tarif').value.trim(),
    start_soc: zahlOderNull('start_soc'),
    end_soc: zahlOderNull('end_soc'),
    geladene_kwh: zahlOderNull('geladene_kwh'),
    ladezeit_min: zahlOderNull('ladezeit_min'),
    kosten_eur: zahlOderNull('kosten_eur') ?? 0,
    zahlungsart_sonderfall: el('zahlungsart_sonderfall').value,
    bemerkungen: el('bemerkungen').value.trim(),
  };
  const fehler = validiere(daten);
  if (fehler) {
    melde(fehler, 'fehler');
    return;
  }
  try {
    if (bearbeitungsId) {
      await api.put(`/ladevorgaenge/${bearbeitungsId}`, daten);
      melde('Ladevorgang aktualisiert.');
    } else {
      await api.post('/ladevorgaenge', daten);
      melde('Ladevorgang gespeichert.');
    }
    setzeZurueck();
  } catch (err) {
    meldeFehler(err);
  }
}

function setzeZurueck() {
  bearbeitungsId = null;
  el('eingabe-form').reset();
  el('datum').value = f.heuteISO();
  el('typ').value = 'AC';
  el('zahlungsart_sonderfall').value = 'Normal';
  el('eingabe-titel').textContent = 'Neuer Ladevorgang';
  el('eingabe-abbrechen').classList.add('versteckt');
  aktualisiereVorschau();
}
