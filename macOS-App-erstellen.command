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

ICON_QUELLE="$ROOT/assets/ladebuch-icon.png"
if [ -f "$ICON_QUELLE" ]; then
  ICONSET="$ROOT/icon.iconset"
  rm -rf "$ICONSET"
  mkdir -p "$ICONSET"
  sips -z 16 16     "$ICON_QUELLE" --out "$ICONSET/icon_16x16.png"      >/dev/null 2>&1 || true
  sips -z 32 32     "$ICON_QUELLE" --out "$ICONSET/icon_16x16@2x.png"   >/dev/null 2>&1 || true
  sips -z 32 32     "$ICON_QUELLE" --out "$ICONSET/icon_32x32.png"      >/dev/null 2>&1 || true
  sips -z 64 64     "$ICON_QUELLE" --out "$ICONSET/icon_32x32@2x.png"   >/dev/null 2>&1 || true
  sips -z 128 128   "$ICON_QUELLE" --out "$ICONSET/icon_128x128.png"    >/dev/null 2>&1 || true
  sips -z 256 256   "$ICON_QUELLE" --out "$ICONSET/icon_128x128@2x.png" >/dev/null 2>&1 || true
  sips -z 256 256   "$ICON_QUELLE" --out "$ICONSET/icon_256x256.png"    >/dev/null 2>&1 || true
  sips -z 512 512   "$ICON_QUELLE" --out "$ICONSET/icon_256x256@2x.png" >/dev/null 2>&1 || true
  sips -z 512 512   "$ICON_QUELLE" --out "$ICONSET/icon_512x512.png"    >/dev/null 2>&1 || true
  sips -z 1024 1024 "$ICON_QUELLE" --out "$ICONSET/icon_512x512@2x.png" >/dev/null 2>&1 || true
  if iconutil -c icns "$ICONSET" -o "$APP/Contents/Resources/icon.icns" >/dev/null 2>&1 \
     && [ -s "$APP/Contents/Resources/icon.icns" ]; then
    echo "Icon erzeugt: $APP/Contents/Resources/icon.icns"
  else
    echo "Hinweis: Icon konnte nicht erzeugt werden – das Standard-Symbol wird verwendet."
  fi
  rm -rf "$ICONSET"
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
