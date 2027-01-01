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

# Fertiges Icon wird nur noch kopiert – keine Umwandlung mit sips/iconutil nötig.
ICON_QUELLE="$ROOT/assets/ladebuch-icon.icns"
if [ -f "$ICON_QUELLE" ]; then
  cp "$ICON_QUELLE" "$APP/Contents/Resources/icon.icns"
fi
if [ -s "$APP/Contents/Resources/icon.icns" ]; then
  echo "Icon eingesetzt: $APP/Contents/Resources/icon.icns"
else
  echo "Hinweis: Icon-Datei fehlt (assets/ladebuch-icon.icns)."
  echo "Bitte im Projektordner 'git pull' ausführen und dieses Skript erneut starten."
fi
touch "$APP"

echo "Fertig! Die App wurde erstellt: $APP"
echo
echo "So geht es weiter:"
echo "  1. Ladebuch.app per Doppelklick starten (Terminal und Browser öffnen sich)."
echo "  2. Für das Dock: Ladebuch.app im Finder einfach ins Dock ziehen."
echo "  3. Beenden mit Strg+C im Terminal-Fenster."
echo
echo "Deine Daten in data/ladebuch.db bleiben dabei unverändert."
echo
echo "Falls statt des ⚡-Icons noch das Standard-Symbol angezeigt wird:"
echo "  im Terminal ausführen: killall Dock Finder"
echo "  (Dock und Finder starten neu und laden das Icon frisch.)"
echo
echo "Zum Schließen dieses Fensters die Eingabetaste drücken …"
read -r || true
