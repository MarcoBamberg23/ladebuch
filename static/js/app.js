import { initDashboard, zeigeDashboard } from './dashboard.js';
import { initHistorie, zeigeHistorie } from './historie.js';
import { initEingabe, zeigeEingabe } from './eingabe.js';
import { initMonate, zeigeMonate } from './monate.js';
import { initEinstellungen, zeigeEinstellungen } from './einstellungen.js';
import { api } from './api.js';
import { melde, meldeFehler } from './ui.js';

const ladefunktionen = {
  dashboard: zeigeDashboard,
  historie: zeigeHistorie,
  eingabe: zeigeEingabe,
  monate: zeigeMonate,
  einstellungen: zeigeEinstellungen,
};

function initServerBeenden() {
  document.getElementById('server-beenden').addEventListener('click', async () => {
    if (!confirm('Möchtest du Ladebuch wirklich beenden?')) return;
    try {
      const antwort = await api.post('/server/beenden', {});
      document.getElementById('server-beenden').classList.add('versteckt');
      document.querySelector('main').innerHTML =
        '<div class="karte schmal"><h2>Ladebuch wird beendet …</h2>' +
        '<p>Du kannst dieses Fenster jetzt schließen.</p></div>';
      melde(antwort.detail);
    } catch (err) {
      meldeFehler(err);
    }
  });
}

function aktiviere(tab) {
  document.querySelectorAll('#tabs button').forEach((b) => {
    b.classList.toggle('aktiv', b.dataset.tab === tab);
  });
  document.querySelectorAll('main > section').forEach((s) => {
    s.classList.toggle('versteckt', s.id !== `tab-${tab}`);
  });
  Promise.resolve(ladefunktionen[tab]()).catch(meldeFehler);
}

document.addEventListener('DOMContentLoaded', () => {
  initDashboard();
  initHistorie();
  initEingabe();
  initMonate();
  initEinstellungen();
  initServerBeenden();

  document.querySelectorAll('#tabs button').forEach((b) => {
    b.addEventListener('click', () => aktiviere(b.dataset.tab));
  });
  window.addEventListener('ladebuch:tab', (e) => aktiviere(e.detail));

  aktiviere('dashboard');
});
