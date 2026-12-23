import { api } from './api.js';
import * as f from './format.js';
import { leerHinweis, melde, meldeFehler } from './ui.js';

const el = (id) => document.getElementById(id);

export function initMonate() {
  el('monat-neu-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const daten = {
      monat: el('neu-monat').value,
      km_start: Number(el('neu-km-start').value),
      km_ende: Number(el('neu-km-ende').value),
    };
    if (!daten.monat) {
      melde('Bitte einen Monat auswählen.', 'fehler');
      return;
    }
    if (daten.km_ende < daten.km_start) {
      melde('km Ende muss größer oder gleich km Start sein.', 'fehler');
      return;
    }
    try {
      await api.post('/monats-km', daten);
      melde(`Monat ${f.fmtMonat(daten.monat)} gespeichert.`);
      await zeigeMonate();
    } catch (err) {
      meldeFehler(err);
    }
  });

  el('monats-km-liste').addEventListener('click', async (e) => {
    const knopf = e.target.closest('button[data-aktion]');
    if (!knopf) return;
    const monat = knopf.dataset.monat;
    if (knopf.dataset.aktion === 'speichern') {
      const zeile = knopf.closest('tr');
      const kmStart = Number(zeile.querySelector('.km-start').value);
      const kmEnde = Number(zeile.querySelector('.km-ende').value);
      if (kmEnde < kmStart) {
        melde('km Ende muss größer oder gleich km Start sein.', 'fehler');
        return;
      }
      try {
        await api.put(`/monats-km/${monat}`, { monat, km_start: kmStart, km_ende: kmEnde });
        melde('Eintrag aktualisiert.');
        await zeigeMonate();
      } catch (err) {
        meldeFehler(err);
      }
    } else if (knopf.dataset.aktion === 'loeschen') {
      if (confirm(`Eintrag für ${f.fmtMonat(monat)} wirklich löschen?`)) {
        try {
          await api.delete(`/monats-km/${monat}`);
          melde('Eintrag gelöscht.');
          await zeigeMonate();
        } catch (err) {
          meldeFehler(err);
        }
      }
    }
  });
}

export async function zeigeMonate() {
  const [liste, uebersicht] = await Promise.all([
    api.get('/monats-km'),
    api.get('/monatsuebersicht'),
  ]);
  renderListe(liste);
  renderUebersicht(uebersicht);
  fuelleNeuForm(liste);
}

function fuelleNeuForm(liste) {
  if (liste.length) {
    const letzter = liste[liste.length - 1];
    el('neu-monat').value = f.naechsterMonat(letzter.monat);
    el('neu-km-start').value = letzter.km_ende;
  } else {
    el('neu-monat').value = f.aktuellerMonat();
    el('neu-km-start').value = '';
  }
  el('neu-km-ende').value = '';
}

function renderListe(liste) {
  const container = el('monats-km-liste');
  if (!liste.length) {
    container.innerHTML = leerHinweis('Noch keine Monats-Kilometerstände gepflegt.');
    return;
  }
  const zeilen = liste.map((m) => `<tr>
    <td>${f.fmtMonat(m.monat)}</td>
    <td class="zahl"><input type="number" class="km-start" value="${m.km_start}" min="0" step="1"></td>
    <td class="zahl"><input type="number" class="km-ende" value="${m.km_ende}" min="0" step="1"></td>
    <td class="zahl">${f.fmtKm(m.km_ende - m.km_start)}</td>
    <td>
      <button class="knopf klein" data-aktion="speichern" data-monat="${m.monat}">Speichern</button>
      <button class="knopf klein gefahr" data-aktion="loeschen" data-monat="${m.monat}">Löschen</button>
    </td>
  </tr>`).join('');
  container.innerHTML = `<table>
    <thead><tr><th>Monat</th><th class="zahl">km Start</th><th class="zahl">km Ende</th><th class="zahl">Kilometer</th><th>Aktionen</th></tr></thead>
    <tbody>${zeilen}</tbody>
  </table>`;
}

function renderUebersicht(uebersicht) {
  const container = el('monatsuebersicht');
  if (!uebersicht.length) {
    container.innerHTML = leerHinweis('Noch keine Daten vorhanden.');
    return;
  }
  const zeilen = uebersicht.map((e) => `<tr class="${e.warnung ? 'warnung' : ''}">
    <td>${f.fmtMonat(e.monat)}</td>
    <td class="zahl">${f.fmtKm(e.km_start)}</td>
    <td class="zahl">${f.fmtKm(e.km_ende)}</td>
    <td class="zahl">${f.fmtKm(e.kilometer)}</td>
    <td class="zahl">${f.fmtKwh(e.geladene_kwh)}</td>
    <td class="zahl">${f.fmtEur(e.kosten_eur)}</td>
    <td class="zahl">${f.fmtPreis(e.gewichteter_preis)}</td>
    <td class="zahl">${f.fmtVerbrauch(e.verbrauch_kwh_100km)}</td>
    <td>${e.warnung ? '<span class="warn-text">⚠ km-Endstand fehlt</span>' : ''}</td>
  </tr>`).join('');
  container.innerHTML = `<table>
    <thead><tr>
      <th>Monat</th><th class="zahl">km Start</th><th class="zahl">km Ende</th>
      <th class="zahl">Kilometer</th><th class="zahl">Geladene kWh</th><th class="zahl">Kosten</th>
      <th class="zahl">Ø Preis</th><th class="zahl">Verbrauch</th><th>Hinweis</th>
    </tr></thead>
    <tbody>${zeilen}</tbody>
  </table>`;
}
