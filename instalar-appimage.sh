#!/usr/bin/env bash
# Androtools — equivalente a "arrastrar la app a Aplicaciones" en Mac.
# Copia el AppImage a ~/Applications y crea el lanzador en el menú.
# No necesita root.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APPDIR="${HOME}/Applications"
DESKTOP_DIR="${HOME}/.local/share/applications"

if (( $# > 0 )); then
    SRC="$(readlink -f "$1")"
else
    SRC="$(find "$SCRIPT_DIR/dist" -maxdepth 1 -name 'Androtools-*.AppImage' 2>/dev/null | head -n 1 || true)"
fi

[[ -f "${SRC:-}" ]] || { echo "No encontré el AppImage. Pásalo como argumento." >&2; exit 1; }

mkdir -p "$APPDIR" "$DESKTOP_DIR"
cp -f "$SRC" "$APPDIR/Androtools.AppImage"
chmod +x "$APPDIR/Androtools.AppImage"

cat > "$DESKTOP_DIR/androtools.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Androtools
GenericName=Android Backup & Diagnostic Toolkit
Comment=Powered by Agdala 2026 — Telegram: https://t.me/Agdala10
Exec=${APPDIR}/Androtools.AppImage
Icon=androtools
Terminal=false
Categories=Utility;Development;System;
StartupNotify=true
EOF

# Icono desde dentro del propio AppImage.
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
( cd "$TMP" && "$APPDIR/Androtools.AppImage" --appimage-extract >/dev/null 2>&1 ) || true
if [[ -f "$TMP/squashfs-root/androtools.png" ]]; then
    mkdir -p "${HOME}/.local/share/icons/hicolor/256x256/apps"
    cp -f "$TMP/squashfs-root/androtools.png" \
        "${HOME}/.local/share/icons/hicolor/256x256/apps/androtools.png"
fi

command -v update-desktop-database >/dev/null 2>&1 && \
    update-desktop-database "$DESKTOP_DIR" >/dev/null 2>&1 || true

printf '\033[1;32mListo:\033[0m %s/Androtools.AppImage\n' "$APPDIR"
printf 'Ya aparece en el menú de aplicaciones. También puedes arrastrarlo a tu dock.\n'
printf 'Contacto: https://t.me/Agdala10\n'
