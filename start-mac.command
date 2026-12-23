#!/bin/bash
# Ladebuch per Doppelklick starten (macOS).
# Voraussetzung: Python 3 ist installiert (https://www.python.org/downloads/).

cd "$(dirname "$0")" || exit 1

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 wurde nicht gefunden."
  echo "Bitte installieren von: https://www.python.org/downloads/"
  echo
  echo "Zum Schließen dieses Fensters die Eingabetaste drücken …"
  read -r
  exit 1
fi

python3 start.py
STATUS=$?

echo
if [ $STATUS -ne 0 ]; then
  echo "Die Anwendung wurde mit einem Fehler beendet (Code $STATUS)."
  echo "Bitte diese Meldung beim Support angeben."
else
  echo "Ladebuch wurde beendet."
fi
echo
echo "Zum Schließen dieses Fensters die Eingabetaste drücken …"
read -r
