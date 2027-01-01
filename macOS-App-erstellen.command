#!/bin/bash
# Erzeugt einmalig die macOS-App "Ladebuch.app" im Projektordner.
# Danach startet ein Doppelklick auf Ladebuch.app die Anwendung.
# Deine Daten in data/ladebuch.db werden dabei nicht verändert.
set -e

ROOT="$(cd "$(dirname "$0")" && pwd)"
APP="$ROOT/Ladebuch.app"

rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"

cat > "$APP/Contents/Info.plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleName</key>
  <string>Ladebuch</string>
  <key>CFBundleDisplayName</key>
  <string>Ladebuch</string>
  <key>CFBundleExecutable</key>
  <string>LadebuchStart</string>
  <key>CFBundleIdentifier</key>
  <string>local.ladebuch.app</string>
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

cat > "$APP/Contents/MacOS/LadebuchStart" <<EOF
#!/bin/bash
# Startet Ladebuch über ein Terminal-Fenster (Beenden mit Strg+C).
osascript -e 'tell application "Terminal" to activate' \\
  -e 'tell application "Terminal" to do script "cd \\"$ROOT\\" && python3 start.py"'
EOF
chmod +x "$APP/Contents/MacOS/LadebuchStart"

if [ -f "$ROOT/assets/ladebuch-icon.png" ]; then
  if ! sips -s format icns "$ROOT/assets/ladebuch-icon.png" --out "$APP/Contents/Resources/icon.icns" >/dev/null 2>&1; then
    echo "Hinweis: Icon konnte nicht erzeugt werden – das Standard-Symbol wird verwendet."
  fi
fi

echo "Fertig! Die App wurde erstellt: $APP"
echo
echo "So geht es weiter:"
echo "  1. Ladebuch.app per Doppelklick starten (Terminal und Browser öffnen sich)."
echo "  2. Für das Dock: Ladebuch.app im Finder einfach ins Dock ziehen."
echo "  3. Beenden mit Strg+C im Terminal-Fenster."
echo
echo "Deine Daten in data/ladebuch.db bleiben dabei unverändert."
echo
echo "Zum Schließen dieses Fensters die Eingabetaste drücken …"
read -r || true
