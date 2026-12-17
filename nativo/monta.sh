#!/bin/zsh
# Compila a janela nativa e monta nativo/saida/J.R.J Arquivo.app. Ícone: o do app antigo, se existir.
set -e
cd "$(dirname "$0")"
A="saida/J.R.J Arquivo.app"
rm -rf saida && mkdir -p "$A/Contents/MacOS" "$A/Contents/Resources"
swiftc -O -target arm64-apple-macos13.0 -o "$A/Contents/MacOS/arquivo" main.swift -framework Cocoa -framework WebKit
[ -f icone.icns ] && cp icone.icns "$A/Contents/Resources/icone.icns"
cat > "$A/Contents/Info.plist" <<P
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>J.R.J · Arquivo</string>
<key>CFBundleDisplayName</key><string>J.R.J · Arquivo</string>
<key>CFBundleIdentifier</key><string>br.jrj.arquivo</string>
<key>CFBundleExecutable</key><string>arquivo</string>
<key>CFBundleIconFile</key><string>icone</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>3.0</string>
<key>CFBundleVersion</key><string>1</string>
<key>LSMinimumSystemVersion</key><string>12.0</string>
<key>NSHighResolutionCapable</key><true/>
<key>NSAppTransportSecurity</key><dict><key>NSAllowsLocalNetworking</key><true/></dict>
</dict></plist>
P
codesign --force -s - "$A"
echo "$A"
