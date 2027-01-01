const dezimal = (dez) => new Intl.NumberFormat('de-DE', {
  minimumFractionDigits: dez,
  maximumFractionDigits: dez,
});

const ganzzahl = new Intl.NumberFormat('de-DE', { maximumFractionDigits: 0 });

export function fmtZahl(wert, dez = 2) {
  if (wert === null || wert === undefined || Number.isNaN(wert)) return '–';
  return dezimal(dez).format(wert);
}

export function fmtKwh(wert) {
  return wert === null || wert === undefined ? '–' : `${fmtZahl(wert, 2)} kWh`;
}

export function fmtEur(wert) {
  return wert === null || wert === undefined ? '–' : `${fmtZahl(wert, 2)} €`;
}

export function fmtPreis(wert) {
  return wert === null || wert === undefined ? '–' : `${fmtZahl(wert, 3)} €/kWh`;
}

export function fmtKm(wert) {
  return wert === null || wert === undefined ? '–' : `${ganzzahl.format(wert)} km`;
}

export function fmtKw(wert) {
  return wert === null || wert === undefined ? '–' : `${fmtZahl(wert, 1)} kW`;
}

export function fmtVerbrauch(wert) {
  return wert === null || wert === undefined ? '–' : `${fmtZahl(wert, 2)} kWh/100 km`;
}

export function fmtProzent(wert) {
  return wert === null || wert === undefined ? '–' : `${fmtZahl(wert, 1)} %`;
}

export function fmtDatum(iso) {
  if (!iso) return '–';
  const [j, m, t] = iso.split('-');
  return `${t}.${m}.${j}`;
}

export const MONATSNAMEN = [
  'Januar', 'Februar', 'März', 'April', 'Mai', 'Juni',
  'Juli', 'August', 'September', 'Oktober', 'November', 'Dezember',
];

export function fmtMonat(monat) {
  if (!monat) return '–';
  const [j, m] = monat.split('-');
  return `${MONATSNAMEN[Number(m) - 1] ?? m} ${j}`;
}

export function fmtMonatKurz(monat) {
  if (!monat) return '–';
  const [j, m] = monat.split('-');
  return `${m}/${j}`;
}

export function heuteISO() {
  const d = new Date();
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

export function aktuellerMonat() {
  return heuteISO().slice(0, 7);
}

export function naechsterMonat(monat) {
  const [j, m] = monat.split('-').map(Number);
  const d = new Date(j, m, 1);
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}`;
}
