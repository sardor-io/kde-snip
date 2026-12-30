#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 sardor-io
# O'chirish: bash uninstall.sh
rm -f ~/.local/bin/snip ~/.local/bin/snip-grab
rm -rf ~/.local/share/snip
rm -f ~/.local/share/applications/snip.desktop ~/.local/share/applications/snip-grab.desktop
rm -f ~/.local/share/kglobalaccel/snip.desktop ~/.config/autostart/snip-a11y.desktop
kbuildsycoca6 >/dev/null 2>&1 || true
echo "Snip o'chirildi. PrtSc tugmasini Spectacle'ga qaytarish: Tizim sozlamalari -> Klaviatura -> Tezkor tugmalar."
