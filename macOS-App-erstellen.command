#!/bin/bash
# Erzeugt einmalig die macOS-Apps im Projektordner:
#   "Ladebuch.app"          – startet die Anwendung ohne Terminal-Fenster
#   "Ladebuch beenden.app"  – beendet den Server wieder (ebenfalls ohne Terminal)
# Deine Daten in data/ladebuch.db werden dabei nicht verändert.
set -e

ROOT="$(cd "$(dirname "$0")" && pwd)"

baue_app() {
  local name="$1"
  local executable="$2"
  local identifier="$3"
  local app="$ROOT/$name.app"

  rm -rf "$app"
  mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"

  cat > "$app/Contents/Info.plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleName</key>
  <string>$name</string>
  <key>CFBundleDisplayName</key>
  <string>$name</string>
  <key>CFBundleExecutable</key>
  <string>$executable</string>
  <key>CFBundleIdentifier</key>
  <string>$identifier</string>
  <key>CFBundlePackageType</key>
  <string>APPL</string>
  <key>CFBundleShortVersionString</key>
  <string>1.0</string>
  <key>CFBundleVersion</key>
  <string>1</string>
  <key>CFBundleIconFile</key>
  <string>icon.icns</string>
  <key>LSMinimumSystemVersion</key>
  <string>10.13</string>
  <key>NSHighResolutionCapable</key>
  <true/>
</dict>
</plist>
EOF
}

baue_app "Ladebuch" "Start" "local.ladebuch.start"
baue_app "Ladebuch beenden" "Beenden" "local.ladebuch.beenden"

cat > "$ROOT/Ladebuch.app/Contents/MacOS/Start" <<EOF
#!/bin/bash
# Startet Ladebuch ohne Terminal-Fenster und öffnet den Browser.
export PATH="/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin:\$PATH"
cd "$ROOT" || exit 1
LOG="/tmp/ladebuch-app.log"

if curl -s -o /dev/null --max-time 2 http://127.0.0.1:8000/; then
  open http://127.0.0.1:8000
  exit 0
fi

python3 start.py > "\$LOG" 2>&1
STATUS=\$?
if [ \$STATUS -ne 0 ]; then
  osascript -e 'display dialog "Ladebuch konnte nicht gestartet werden. Details stehen in /tmp/ladebuch-app.log" with title "Ladebuch – Fehler" buttons {"OK"} default button "OK"'
  open "\$LOG"
fi
EOF
chmod +x "$ROOT/Ladebuch.app/Contents/MacOS/Start"

cat > "$ROOT/Ladebuch beenden.app/Contents/MacOS/Beenden" <<'EOF'
#!/bin/bash
# Beendet den Ladebuch-Server ohne Terminal-Fenster.
if pgrep -f "uvicorn app.main:app" >/dev/null 2>&1; then
  pkill -f "uvicorn app.main:app"
  osascript -e 'display notification "Der Server wurde beendet." with title "Ladebuch"'
else
  osascript -e 'display notification "Ladebuch lief gerade nicht." with title "Ladebuch"'
fi
EOF
chmod +x "$ROOT/Ladebuch beenden.app/Contents/MacOS/Beenden"

# Fertiges Icon wird nur noch kopiert – keine Umwandlung mit sips/iconutil nötig.
ICON_QUELLE="$ROOT/assets/ladebuch-icon.icns"
if [ -f "$ICON_QUELLE" ]; then
  cp "$ICON_QUELLE" "$ROOT/Ladebuch.app/Contents/Resources/icon.icns"
fi
if [ -s "$ROOT/Ladebuch.app/Contents/Resources/icon.icns" ]; then
  echo "Icon eingesetzt: $ROOT/Ladebuch.app/Contents/Resources/icon.icns"
else
  echo "Hinweis: Icon-Datei fehlt (assets/ladebuch-icon.icns)."
  echo "Bitte im Projektordner 'git pull' ausführen und dieses Skript erneut starten."
fi
touch "$ROOT/Ladebuch.app" "$ROOT/Ladebuch beenden.app"

echo "Fertig! Erstellt wurden:"
echo "  $ROOT/Ladebuch.app"
echo "  $ROOT/Ladebuch beenden.app"
echo
echo "So geht es weiter – ganz ohne Terminal-Fenster:"
echo "  1. Ladebuch.app per Doppelklick starten (Browser öffnet sich automatisch)."
echo "  2. Beide Apps bei Bedarf ins Dock ziehen."
echo "  3. Stoppen: 'Ladebuch beenden.app' per Doppelklick starten."
echo "  4. Läuft der Server schon, öffnet ein erneuter Start nur den Browser."
echo
echo "Der allererste Start kann 1–2 Minuten dauern (Umgebung wird eingerichtet)."
echo "Bei Problemen wird automatisch die Log-Datei /tmp/ladebuch-app.log geöffnet."
echo
echo "Falls statt des ⚡-Icons das Standard-Symbol erscheint: 'killall Dock Finder' im Terminal."
echo
echo "Deine Daten in data/ladebuch.db bleiben dabei unverändert."
echo
echo "Zum Schließen dieses Fensters die Eingabetaste drücken …"
read -r || true
