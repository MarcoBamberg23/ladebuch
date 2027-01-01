async function anfrage(pfad, optionen = {}) {
  const antwort = await fetch(`/api${pfad}`, {
    headers: { 'Content-Type': 'application/json' },
    ...optionen,
  });
  if (!antwort.ok) {
    let nachricht = `${antwort.status} ${antwort.statusText}`;
    try {
      const fehler = await antwort.json();
      if (typeof fehler.detail === 'string') {
        nachricht = fehler.detail;
      } else if (fehler.detail) {
        nachricht = JSON.stringify(fehler.detail);
      }
    } catch {
      // Antwort enthielt kein JSON – Statustext verwenden
    }
    throw new Error(nachricht);
  }
  if (antwort.status === 204) return null;
  return antwort.json();
}

export const api = {
  get: (pfad) => anfrage(pfad),
  post: (pfad, daten) => anfrage(pfad, { method: 'POST', body: JSON.stringify(daten) }),
  put: (pfad, daten) => anfrage(pfad, { method: 'PUT', body: JSON.stringify(daten) }),
  delete: (pfad) => anfrage(pfad, { method: 'DELETE' }),
};
