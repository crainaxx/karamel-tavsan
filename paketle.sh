#!/bin/bash
# uygulama/ klasöründen "Karamel Tavsan.app" ve paylaşılacak zip'i oluşturur.
set -euo pipefail
cd "$(dirname "$0")"
APP="cikti/Karamel Tavsan.app"
rm -rf cikti
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
cp uygulama/Info.plist "$APP/Contents/"
cp uygulama/KaramelTavsan "$APP/Contents/MacOS/"
chmod +x "$APP/Contents/MacOS/KaramelTavsan"
cp -R uygulama/main.js uygulama/index.html uygulama/icon.icns uygulama/frames "$APP/Contents/Resources/"
(cd cikti && zip -qry Karamel-Tavsan.zip "Karamel Tavsan.app")
echo "Hazır: cikti/Karamel-Tavsan.zip"
