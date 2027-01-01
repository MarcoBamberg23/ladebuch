import { api } from './api.js';
import * as f from './format.js';
import { escapeHtml, leerHinweis } from './ui.js';

const charts = {};
const FARBEN = ['#0b7a75', '#2196f3', '#f4a261', '#9c6ade', '#e76f51', '#6a994e', '#bc4749', '#577590', '#f2cc8f', '#8d99ae'];

export function initDashboard() {
  if (window.Chart) {
    Chart.defaults.locale = 'de-DE';
    Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
  }
}

function neuChart(id, konfig) {
  if (charts[id]) charts[id].destroy();
  charts[id] = new Chart(document.getElementById(id), konfig);
}

function leerOderChart(canvasId, istLeer, renderFn) {
  const canvas = document.getElementById(canvasId);
  const karte = canvas.parentElement;
  let hinweis = karte.querySelector('.leer-hinweis');
  if (istLeer) {
    if (charts[canvasId]) {
      charts[canvasId].destroy();
      delete charts[canvasId];
    }
    canvas.classList.add('versteckt');
    if (!hinweis) {
      hinweis = document.createElement('p');
      hinweis.className = 'leer-hinweis';
      karte.appendChild(hinweis);
    }
    hinweis.textContent = 'Noch keine Daten vorhanden.';
    hinweis.classList.remove('versteckt');
  } else {
    canvas.classList.remove('versteckt');
    if (hinweis) hinweis.classList.add('versteckt');
    renderFn();
  }
}

function kpiKarte(titel, wert, detail = '', haupt = false) {
  return `<div class="kpi-karte${haupt ? ' hauptmetrik' : ''}">
    <div class="kpi-titel">${escapeHtml(titel)}</div>
    <div class="kpi-wert">${wert}</div>
    <div class="kpi-detail">${detail}</div>
  </div>`;
}

function renderKpis(k) {
  const acDc = `AC: ${f.fmtKwh(k.ac_kwh)} (${f.fmtProzent(k.ac_anteil_prozent)})<br>DC: ${f.fmtKwh(k.dc_kwh)} (${f.fmtProzent(k.dc_anteil_prozent)})`;
  document.getElementById('kpi-grid').innerHTML = [
    kpiKarte(
      'Gefahrene km',
      f.fmtKm(k.gefahrene_km),
      k.uebernahmedatum
        ? `seit ${f.fmtDatum(k.uebernahmedatum)} · Start: ${f.fmtKm(k.km_start_uebernahme)}`
        : 'Bitte zuerst die Stammdaten pflegen'
    ),
    kpiKarte('Geladene Energie gesamt', f.fmtKwh(k.geladene_kwh_gesamt), `${k.anzahl_ladevorgaenge} Ladevorgänge<br>${acDc}`),
    kpiKarte('Gesamtkosten', f.fmtEur(k.gesamtkosten_eur), 'Summe aller Ladevorgänge'),
    kpiKarte(
      'Ø Preis (gewichtet)',
      f.fmtPreis(k.gewichteter_preis),
      `Hauptmetrik: Gesamtkosten ÷ geladene kWh<br>ungewichtet (ergänzend): ${f.fmtPreis(k.ungewichteter_preis)}`,
      true
    ),
    kpiKarte('Ø Verbrauch', f.fmtVerbrauch(k.durchschnittsverbrauch_kwh_100km), 'geladene kWh ÷ gefahrene km × 100'),
    kpiKarte(
      'Geschätzte Akkukapazität',
      f.fmtKwh(k.akkukapazitaet_kwh),
      k.akkukapazitaet_anzahl
        ? `aus ${k.akkukapazitaet_anzahl} Ladevorgängen mit SoC-Angaben<br>geladene kWh ÷ SoC-Differenz × 100 (ohne Ladeverluste)`
        : 'Noch keine Ladevorgänge mit Start-/End-SoC vorhanden'
    ),
    kpiKarte(
      'Prognose Laufleistung',
      k.prognose_km_pro_jahr !== null ? `${f.fmtKm(Math.round(k.prognose_km_pro_jahr))} / Jahr` : '–',
      k.tage_seit_uebernahme !== null ? `hochgerechnet aus ${k.tage_seit_uebernahme} Tagen seit Übernahme` : ''
    ),
  ].join('');
}

function renderChartVerbrauch(reihe) {
  neuChart('chart-verbrauch', {
    data: {
      labels: reihe.map((r) => f.fmtMonatKurz(r.monat)),
      datasets: [
        {
          type: 'bar',
          label: 'Gefahrene km',
          data: reihe.map((r) => r.kilometer),
          backgroundColor: '#cfe3e1',
          yAxisID: 'y1',
          order: 2,
        },
        {
          type: 'line',
          label: 'Verbrauch (kWh/100 km)',
          data: reihe.map((r) => r.verbrauch),
          borderColor: '#0b7a75',
          backgroundColor: '#0b7a75',
          tension: 0.25,
          spanGaps: true,
          yAxisID: 'y',
          order: 1,
        },
      ],
    },
    options: {
      plugins: {
        legend: { display: true },
        tooltip: {
          callbacks: {
            label: (c) => (c.dataset.yAxisID === 'y1'
              ? ` Gefahrene Kilometer: ${f.fmtKm(c.parsed.y)}`
              : ` Verbrauch: ${f.fmtVerbrauch(c.parsed.y)}`),
          },
        },
      },
      scales: {
        y: { position: 'left', title: { display: true, text: 'kWh/100 km' } },
        y1: {
          position: 'right',
          title: { display: true, text: 'Gefahrene km' },
          grid: { drawOnChartArea: false },
        },
      },
    },
  });
}

function renderChartKosten(reihe) {
  neuChart('chart-kosten', {
    type: 'bar',
    data: {
      labels: reihe.map((r) => f.fmtMonatKurz(r.monat)),
      datasets: [
        { label: 'AC', data: reihe.map((r) => r.ac_kosten), backgroundColor: '#0b7a75', stack: 'kosten' },
        { label: 'DC', data: reihe.map((r) => r.dc_kosten), backgroundColor: '#f4a261', stack: 'kosten' },
      ],
    },
    options: {
      plugins: {
        tooltip: { callbacks: { label: (c) => ` ${c.dataset.label}: ${f.fmtEur(c.parsed.y)}` } },
      },
      scales: {
        x: { stacked: true },
        y: { stacked: true, title: { display: true, text: 'Kosten (€)' } },
      },
    },
  });
}

function renderChartAnbieter(anbieter) {
  const gesamt = anbieter.reduce((s, a) => s + a.kwh, 0);
  neuChart('chart-anbieter', {
    type: 'doughnut',
    data: {
      labels: anbieter.map((a) => a.anbieter),
      datasets: [{
        data: anbieter.map((a) => a.kwh),
        backgroundColor: anbieter.map((_, i) => FARBEN[i % FARBEN.length]),
      }],
    },
    options: {
      plugins: {
        legend: { position: 'right' },
        tooltip: {
          callbacks: {
            label: (c) => {
              const anteil = gesamt > 0 ? (c.parsed / gesamt) * 100 : 0;
              return ` ${c.label}: ${f.fmtKwh(c.parsed)} (${f.fmtProzent(anteil)})`;
            },
          },
        },
      },
    },
  });
}

function renderAnbieterTabelle(anbieter) {
  const container = document.getElementById('anbieter-tabelle');
  if (!anbieter.length) {
    container.innerHTML = leerHinweis('Noch keine Ladevorgänge vorhanden.');
    return;
  }
  const zeilen = anbieter.map((a) => `<tr>
    <td>${escapeHtml(a.anbieter)}</td>
    <td class="zahl">${a.anzahl}</td>
    <td class="zahl">${f.fmtKwh(a.kwh)}</td>
    <td class="zahl">${f.fmtEur(a.kosten)}</td>
    <td class="zahl">${f.fmtPreis(a.preis)}</td>
  </tr>`).join('');
  container.innerHTML = `<table>
    <thead><tr><th>Anbieter / Tarif</th><th class="zahl">Ladevorgänge</th><th class="zahl">Geladene kWh</th><th class="zahl">Kosten</th><th class="zahl">Ø Preis (gewichtet)</th></tr></thead>
    <tbody>${zeilen}</tbody>
  </table>`;
}

function kostenZellen(z) {
  return `<td class="zahl">${f.fmtKwh(z.kwh)}</td><td class="zahl">${f.fmtEur(z.kosten)}</td><td class="zahl">${f.fmtPreis(z.preis)}</td>`;
}

const KOSTEN_KOPF = '<tr><th colspan="2">Monat / Typ</th><th class="zahl">Summe kWh</th><th class="zahl">Summe Kosten</th><th class="zahl">Gewichteter Preis</th></tr>';

function renderLadekosten(daten) {
  const container = document.getElementById('ladekosten-tabellen');
  if (!daten.jahre.length) {
    container.innerHTML = leerHinweis('Noch keine Ladevorgänge vorhanden.');
    return;
  }
  let html = '';
  for (const j of daten.jahre) {
    html += `<h3>${j.jahr}</h3><table><thead>${KOSTEN_KOPF}</thead><tbody>`;
    for (const m of j.monate) {
      html += `<tr class="monat-gruppe"><td>${f.fmtMonat(m.monat)}</td><td>Gesamt</td>${kostenZellen(m.gesamt)}</tr>`;
      if (m.AC) html += `<tr class="typ-zeile"><td></td><td class="typ-eingerueckt">AC</td>${kostenZellen(m.AC)}</tr>`;
      if (m.DC) html += `<tr class="typ-zeile"><td></td><td class="typ-eingerueckt">DC</td>${kostenZellen(m.DC)}</tr>`;
    }
    html += `<tr class="summe"><td colspan="2">${j.jahr} – AC gesamt</td>${kostenZellen(j.ac_gesamt)}</tr>`;
    html += `<tr class="summe"><td colspan="2">${j.jahr} – DC gesamt</td>${kostenZellen(j.dc_gesamt)}</tr>`;
    html += `<tr class="summe"><td colspan="2">${j.jahr} gesamt</td>${kostenZellen(j.jahr_gesamt)}</tr>`;
    html += '</tbody></table>';
  }
  html += `<h3>Über alle Jahre</h3><table><thead>${KOSTEN_KOPF}</thead><tbody>
    <tr class="gesamtsumme"><td colspan="2">Gesamtsumme</td>${kostenZellen(daten.gesamtsumme)}</tr>
  </tbody></table>`;
  container.innerHTML = html;
}

export async function zeigeDashboard() {
  const [daten, ladekosten] = await Promise.all([
    api.get('/dashboard'),
    api.get('/ladekosten-monatlich'),
  ]);
  renderKpis(daten.kpis);
  leerOderChart('chart-verbrauch', daten.monatsverbrauch.length === 0, () => renderChartVerbrauch(daten.monatsverbrauch));
  leerOderChart('chart-kosten', daten.monatskosten.length === 0, () => renderChartKosten(daten.monatskosten));
  leerOderChart('chart-anbieter', daten.anbieter.length === 0, () => renderChartAnbieter(daten.anbieter));
  renderAnbieterTabelle(daten.anbieter);
  renderLadekosten(ladekosten);
}
