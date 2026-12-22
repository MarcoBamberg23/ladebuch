import { api } from './api.js';
import * as f from './format.js';
import { escapeHtml, leerHinweis, melde, meldeFehler, sonderfallBadge, tabWechseln } from './ui.js';
import { starteBearbeitung } from './eingabe.js';

let letzteListe = [];

export function initHistorie() {
  document.getElementById('filter-form').addEventListener('submit', (e) => {
    e.preventDefault();
    zeigeHistorie().catch(meldeFehler);
  });
  document.getElementById('filter-reset').addEventListener('click', () => {
    document.getElementById('filter-form').reset();
    zeigeHistorie().catch(meldeFehler);
  });
  document.getElementById('historie-tabelle').addEventListener('click', (e) => {
    const knopf = e.target.closest('button[data-aktion]');
    if (!knopf) return;
    const v = letzteListe.find((x) => x.id === Number(knopf.dataset.id));
    if (!v) return;
    if (knopf.dataset.aktion === 'bearbeiten') {
      starteBearbeitung(v);
      tabWechseln('eingabe');
    } else if (knopf.dataset.aktion === 'loeschen') {
      const frag = `Ladevorgang vom ${f.fmtDatum(v.datum)} (${f.fmtKwh(v.geladene_kwh)}) wirklich löschen?`;
      if (confirm(frag)) {
        api.delete(`/ladevorgaenge/${v.id}`)
          .then(() => {
            melde('Ladevorgang gelöscht.');
            return zeigeHistorie();
          })
          .catch(meldeFehler);
      }
    }
  });
}

function filterParameter() {
  const p = new URLSearchParams();
  const felder = {
    q: 'filter-q',
    von: 'filter-von',
    bis: 'filter-bis',
    typ: 'filter-typ',
    anbieter: 'filter-anbieter',
    sonderfall: 'filter-sonderfall',
  };
  for (const [key, id] of Object.entries(felder)) {
    const wert = document.getElementById(id).value.trim();
    if (wert) p.set(key, wert);
  }
  const s = p.toString();
  return s ? `?${s}` : '';
}

function socText(v) {
  if (v.start_soc === null && v.end_soc === null) return '–';
  const start = v.start_soc === null ? '?' : f.fmtZahl(v.start_soc, 0);
  const ende = v.end_soc === null ? '?' : f.fmtZahl(v.end_soc, 0);
  return `${start} → ${ende} %`;
}

function renderTabelle(liste) {
  const container = document.getElementById('historie-tabelle');
  if (!liste.length) {
    container.innerHTML = leerHinweis('Keine Ladevorgänge gefunden.');
    return;
  }
  const zeilen = liste.map((v) => `<tr>
    <td>${f.fmtDatum(v.datum)}</td>
    <td>${escapeHtml(v.ort_ladesaeule) || '–'}</td>
    <td>${escapeHtml(v.typ)}</td>
    <td>${escapeHtml(v.anbieter_tarif) || '–'}</td>
    <td class="zahl">${socText(v)}</td>
    <td class="zahl">${f.fmtKwh(v.geladene_kwh)}</td>
    <td class="zahl">${v.ladezeit_min !== null ? `${f.fmtZahl(v.ladezeit_min, 0)} min` : '–'}</td>
    <td class="zahl">${f.fmtEur(v.kosten_eur)}${sonderfallBadge(v.zahlungsart_sonderfall)}</td>
    <td class="zahl">${f.fmtPreis(v.preis_pro_kwh)}</td>
    <td class="zahl">${f.fmtKw(v.ladeleistung_kw)}</td>
    <td>${escapeHtml(v.bemerkungen) || '–'}</td>
    <td>
      <button class="knopf klein" data-aktion="bearbeiten" data-id="${v.id}">Bearbeiten</button>
      <button class="knopf klein gefahr" data-aktion="loeschen" data-id="${v.id}">Löschen</button>
    </td>
  </tr>`).join('');
  container.innerHTML = `<table>
    <thead><tr>
      <th>Datum</th><th>Ort / Ladesäule</th><th>Typ</th><th>Anbieter / Tarif</th>
      <th class="zahl">SoC</th><th class="zahl">kWh</th><th class="zahl">Ladezeit</th>
      <th class="zahl">Kosten</th><th class="zahl">€/kWh</th><th class="zahl">Ø kW</th>
      <th>Bemerkungen</th><th>Aktionen</th>
    </tr></thead>
    <tbody>${zeilen}</tbody>
  </table>`;
}

export async function zeigeHistorie() {
  const optionen = await api.get('/ladevorgaenge/optionen');
  const select = document.getElementById('filter-anbieter');
  const aktuell = select.value;
  select.innerHTML = '<option value="">Alle</option>' + optionen.anbieter
    .map((a) => `<option value="${escapeHtml(a)}">${escapeHtml(a)}</option>`)
    .join('');
  select.value = aktuell;

  const liste = await api.get(`/ladevorgaenge${filterParameter()}`);
  letzteListe = liste;
  renderTabelle(liste);
}
