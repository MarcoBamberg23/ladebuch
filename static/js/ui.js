let timer = null;

export function melde(text, typ = 'info') {
  const el = document.getElementById('meldung');
  el.textContent = text;
  el.className = `meldung ${typ}`;
  if (timer) clearTimeout(timer);
  timer = setTimeout(() => el.classList.add('versteckt'), 6000);
}

export function meldeFehler(err) {
  melde(`Fehler: ${err && err.message ? err.message : err}`, 'fehler');
}

const ESCAPE = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };

export function escapeHtml(wert) {
  return String(wert ?? '').replace(/[&<>"']/g, (c) => ESCAPE[c]);
}

const BADGE_KLASSEN = {
  'Kostenlos': 'badge-kostenlos',
  'Bonus/Coins': 'badge-bonus',
  'Gutschrift': 'badge-gutschrift',
};

export function sonderfallBadge(wert) {
  if (!wert || wert === 'Normal') return '';
  const klasse = BADGE_KLASSEN[wert] || '';
  return ` <span class="badge ${klasse}">${escapeHtml(wert)}</span>`;
}

export function leerHinweis(text) {
  return `<p class="leer-hinweis">${escapeHtml(text)}</p>`;
}

export function tabWechseln(tab) {
  window.dispatchEvent(new CustomEvent('ladebuch:tab', { detail: tab }));
}
