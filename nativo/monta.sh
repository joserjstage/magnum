#!/bin/zsh
# Compila a janela nativa e monta nativo/saida/Magnum.app, apontada para esta pasta do projeto.
# Precisa do Swift (xcode-select --install). Ícone: nativo/icone.icns, se existir.
set -e
cd "$(dirname "$0")"
RAIZ="$(cd .. && pwd)"
mkdir -p saida
TMP=$(mktemp -d "saida/.build.XXXXXXXX")
trap 'rm -rf "$TMP"' EXIT
A="$TMP/Magnum.app"
mkdir -p "$A/Contents/MacOS" "$A/Contents/Resources"
B="$A/Contents/MacOS/magnum"
swiftc -O -target arm64-apple-macos13.0 -o "$B.arm64" main.swift -framework Cocoa -framework WebKit
if swiftc -O -target x86_64-apple-macos13.0 -o "$B.x86_64" main.swift -framework Cocoa -framework WebKit 2>/dev/null; then
  lipo -create -output "$B" "$B.arm64" "$B.x86_64"
  rm "$B.arm64" "$B.x86_64"     # Mac com Apple Silicon e com Intel
else
  [[ "$(uname -m)" == arm64 ]] || { echo "Falha ao compilar para Intel." >&2; exit 1; }
  rm -f "$B.x86_64"
  mv "$B.arm64" "$B"
fi
printf '%s\n' "$RAIZ" > "$A/Contents/Resources/raiz.txt"
[ -f icone.icns ] && cp icone.icns "$A/Contents/Resources/icone.icns"
cat > "$A/Contents/Info.plist" <<P
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>Magnum</string>
<key>CFBundleDisplayName</key><string>Magnum</string>
<key>CFBundleIdentifier</key><string>local.magnum.app</string>
<key>CFBundleExecutable</key><string>magnum</string>
<key>CFBundleIconFile</key><string>icone</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>1.0</string>
<key>CFBundleVersion</key><string>1</string>
<key>LSMinimumSystemVersion</key><string>13.0</string>
<key>NSHighResolutionCapable</key><true/>
<key>NSAppTransportSecurity</key><dict><key>NSAllowsLocalNetworking</key><true/></dict>
</dict></plist>
P
codesign --force -s - "$A"
codesign --verify "$A"
DEST="saida/Magnum.app"
if [[ -e "$DEST" ]]; then
  mv "$DEST" "$TMP/anterior.app"
fi
if ! mv "$A" "$DEST"; then
  if [[ -e "$TMP/anterior.app" ]]; then
    mv "$TMP/anterior.app" "$DEST" || { trap - EXIT; echo "Cópia anterior em $TMP/anterior.app" >&2; }
  fi
  exit 1
fi
echo "$DEST"
