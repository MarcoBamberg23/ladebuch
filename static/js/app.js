import { initDashboard, zeigeDashboard } from './dashboard.js';
import { initHistorie, zeigeHistorie } from './historie.js';
import { initEingabe, zeigeEingabe } from './eingabe.js';
import { initMonate, zeigeMonate } from './monate.js';
import { initEinstellungen, zeigeEinstellungen } from './einstellungen.js';
import { meldeFehler } from './ui.js';

const ladefunktionen = {
  dashboard: zeigeDashboard,
  historie: zeigeHistorie,
  eingabe: zeigeEingabe,
  monate: zeigeMonate,
  einstellungen: zeigeEinstellungen,
};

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

  document.querySelectorAll('#tabs button').forEach((b) => {
    b.addEventListener('click', () => aktiviere(b.dataset.tab));
  });
  window.addEventListener('ladebuch:tab', (e) => aktiviere(e.detail));

  aktiviere('dashboard');
});
