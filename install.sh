#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 sardor-io
# Usage: bash install.sh   (without sudo; it asks for the password only if packages are missing)
set -e
[ "$(id -u)" = 0 ] && { echo "Run without sudo: bash $0"; exit 1; }
D=$(dirname "$(readlink -f "$0")")
BIN="$HOME/.local/bin"; SHARE="$HOME/.local/share"

echo "1/4 Packages"
if command -v apt-get >/dev/null; then
    PKGS="python3-pyside6.qtwidgets python3-pyside6.qtdbus python3-gi gir1.2-atspi-2.0 wl-clipboard libnotify-bin kde-spectacle gcc libc6-dev tesseract-ocr tesseract-ocr-rus tesseract-ocr-uzb tesseract-ocr-uzb-cyrl"
    MISSING=""
    for p in $PKGS; do dpkg -s "$p" >/dev/null 2>&1 || MISSING="$MISSING $p"; done
    [ -z "$MISSING" ] || { echo "Installing:$MISSING"; sudo apt-get install -y $MISSING; }
else
    echo "  Not a Debian/Ubuntu system: install the packages listed in README.md yourself."
fi

echo "2/4 Files"
mkdir -p "$BIN" "$SHARE/snip/icons" "$SHARE/applications" "$SHARE/kglobalaccel" "$HOME/.config/autostart"
gcc -O2 -Wall -Wno-builtin-declaration-mismatch -o "$BIN/snip-grab" "$D/snip-grab.c" \
    -l:libgio-2.0.so.0 -l:libgobject-2.0.so.0 -l:libglib-2.0.so.0
install -m755 "$D/snip" "$BIN/snip"
install -m644 "$D/a11y_text.py" "$SHARE/snip/"
cp "$D"/icons/* "$SHARE/snip/icons/"
for f in snip snip-grab; do
    sed "s|@HOME@|$HOME|g" "$D/desktop/$f.desktop" > "$SHARE/applications/$f.desktop"
done
cp "$SHARE/applications/snip.desktop" "$SHARE/kglobalaccel/snip.desktop"
cp "$D/desktop/snip-a11y.desktop" "$HOME/.config/autostart/"
kbuildsycoca6 >/dev/null 2>&1 || true

echo "3/4 Shortcuts: PrtSc and Win+Shift+S move from Spectacle to Snip"
K() { gdbus call --session -d org.kde.kglobalaccel -o /kglobalaccel -m "org.kde.KGlobalAccel.$1" "${@:2}" >/dev/null || true; }
A="['snip.desktop','_launch','Skrinshot (Windows uslubi)','Skrinshot (Windows uslubi)']"
K setForeignShortcutKeys "['org.kde.spectacle.desktop','RectangularRegionScreenShot','Spectacle','Capture Rectangular Region']" "[([318767113, 0, 0, 0],)]"
K setForeignShortcutKeys "['org.kde.spectacle.desktop','_launch','Spectacle','Spectacle']" "@a(ai) []"
K doRegister "$A"
K setForeignShortcutKeys "$A" "[([16777225, 0, 0, 0],), ([301989971, 0, 0, 0],)]"

echo "4/4 Self-test (opens the panel for a moment)"
if "$BIN/snip" --selftest; then
    echo "Done. Press PrtSc or Win+Shift+S."
else
    echo "Failed. See ~/.cache/snip.log"; exit 1
fi
