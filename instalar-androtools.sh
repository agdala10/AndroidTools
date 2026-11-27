#!/usr/bin/env bash
# ============================================================
# Androtools — Instalador adaptable a escritorios Linux
# Powered by Agdala 2026 • Telegram: https://t.me/Agdala10
# ============================================================
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP="androtools"

if [[ -t 1 ]]; then
    C=$'\033[1;36m'; G=$'\033[1;32m'; A=$'\033[1;33m'; R=$'\033[1;31m'; Z=$'\033[0m'
else
    C=''; G=''; A=''; R=''; Z=''
fi
info() { printf '%b\n' "${C}::${Z} $*"; }
ok()   { printf '%b\n' "${G}[OK]${Z} $*"; }
warn() { printf '%b\n' "${A}[AVISO]${Z} $*"; }
die()  { printf '%b\n' "${R}[ERROR]${Z} $*" >&2; exit 1; }

# ---------------- Opciones ----------------
SCOPE="user"           # user | system
DESKTOP_ICON=0
UNINSTALL=0
ORIGINAL_ARGS=("$@")

usage() {
    cat <<EOF
${C}Androtools — Instalador${Z}
Uso: $0 [opciones]

  --user            Instalar para el usuario actual (predeterminado).
  --system          Instalar para todos los usuarios (requiere sudo).
  --desktop-icon    Crear además un lanzador en el escritorio.
  --uninstall       Desinstalar la copia instalada.
  -h, --help        Mostrar esta ayuda.

Detecta automáticamente el escritorio (GNOME, KDE Plasma, Cinnamon,
XFCE, MATE, LXQt, Budgie, Deepin, Pantheon, Unity u otro) y aplica
las rutas y la actualización de cachés correspondientes.
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --user) SCOPE="user"; shift ;;
        --system) SCOPE="system"; shift ;;
        --desktop-icon) DESKTOP_ICON=1; shift ;;
        --uninstall) UNINSTALL=1; shift ;;
        -h|--help) usage; exit 0 ;;
        *) die "Opción desconocida: $1  (usa --help)" ;;
    esac
done

# Si piden ámbito sistema y no son root, reejecutan con sudo.
if [[ "$SCOPE" == "system" && $EUID -ne 0 ]]; then
    ARGS=()
    for a in "${ORIGINAL_ARGS[@]}"; do
        [[ "$a" == "--system" ]] && continue
        ARGS+=("$a")
    done
    info "Solicitando permisos de administrador…"
    exec sudo -E bash "$SRC/$(basename "${BASH_SOURCE[0]}")" --system "${ARGS[@]}"
fi

# ---------------- Detección de escritorio ----------------
detect_de() {
    local de="${XDG_CURRENT_DESKTOP:-${DESKTOP_SESSION:-}}"
    de="${de,,}"
    case "$de" in
        *ubuntu*|*gnome*)   echo "GNOME" ;;
        *kde*|*plasma*)     echo "KDE Plasma" ;;
        *cinnamon*)         echo "Cinnamon" ;;
        *xfce*)             echo "XFCE" ;;
        *mate*)             echo "MATE" ;;
        *lxqt*)             echo "LXQt" ;;
        *lxde*)             echo "LXDE" ;;
        *budgie*)           echo "Budgie" ;;
        *deepin*)           echo "Deepin" ;;
        *pantheon*)         echo "Pantheon" ;;
        *unity*)            echo "Unity" ;;
        *hyprland*|*sway*)  echo "Wayland (tiling)" ;;
        *)
            if [[ -n "${KDE_FULL_SESSION:-}" ]]; then echo "KDE Plasma"
            elif [[ -n "${GDMSESSION:-}" && -n "$GDMSESSION" ]]; then echo "$GDMSESSION"
            else echo "Genérico (XDG)" ; fi ;;
    esac
}
DE="$(detect_de)"

detect_terminal() {
    local t
    for t in gnome-terminal konsole xfce4-terminal mate-terminal tilix qterminal lxterminal kitty alacritty xterm; do
        command -v "$t" >/dev/null 2>&1 && { echo "$t"; return; }
    done
    echo "x-terminal-emulator"
}
TERM_BIN="$(detect_terminal)"

# ---------------- Rutas ----------------
if [[ "$SCOPE" == "system" ]]; then
    DEST="/opt/$APP"
    APPS_DIR="/usr/share/applications"
    ICON_ROOT="/usr/share/icons"
    BIN_DIR="/usr/local/bin"
else
    DEST="${XDG_DATA_HOME:-$HOME/.local/share}/$APP"
    APPS_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
    ICON_ROOT="${XDG_DATA_HOME:-$HOME/.local/share}/icons"
    BIN_DIR="$HOME/.local/bin"
fi
DESKTOP_FILE="$APPS_DIR/$APP.desktop"

# ---------------- Desinstalar ----------------
if [[ $UNINSTALL -eq 1 ]]; then
    info "Desinstalando Androtools…"
    rm -rf "$DEST"
    rm -f "$DESKTOP_FILE"
    find "$ICON_ROOT" -path "*/apps/$APP.*" -delete 2>/dev/null || true
    rm -f "$BIN_DIR/$APP" "$BIN_DIR/androtools-cli"
    [[ -f "$HOME/Desktop/$APP.desktop" ]] && rm -f "$HOME/Desktop/$APP.desktop"
    command -v update-desktop-database >/dev/null && update-desktop-database "$APPS_DIR" 2>/dev/null || true
    command -v kbuildsycoca6 >/dev/null && kbuildsycoca6 2>/dev/null || true
    command -v kbuildsycoca5 >/dev/null && kbuildsycoca5 2>/dev/null || true
    ok "Androtools desinstalado de $DEST"
    exit 0
fi

# ---------------- Instalar ----------------
[[ -f "$SRC/androtools_gui.py" && -f "$SRC/androtools.sh" ]] || die "No encuentro los archivos de Androtools en $SRC"

info "Escritorio detectado : $DE"
info "Terminal detectado   : $TERM_BIN"
info "Ámbito               : $SCOPE"
info "Destino              : $DEST"

mkdir -p "$DEST" "$APPS_DIR" "$ICON_ROOT" "$BIN_DIR"

info "Copiando aplicación…"
if command -v rsync >/dev/null 2>&1; then
    rsync -a --exclude '__pycache__' --exclude '.first_run_done' \
        --exclude '*.log' "$SRC/" "$DEST/"
else
    cp -a "$SRC/." "$DEST/"
fi
rm -rf "$DEST/__pycache__" "$DEST/.first_run_done"
find "$DEST" -name '*.log' -delete
chmod +x "$DEST/androtools.sh" "$DEST/androtools_gui.py" "$DEST/lanzar-androtools.sh" 2>/dev/null || true

# ---------------- Iconos (SVG + PNG en tamaños estándar) ----------------
info "Generando iconos…"
mkdir -p "$ICON_ROOT/hicolor/scalable/apps"
cp -f "$SRC/androtools.svg" "$ICON_ROOT/hicolor/scalable/apps/$APP.svg"
python3 - "$SRC/androtools.svg" "$ICON_ROOT" "$APP" <<'PY'
import sys
import gi
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf
from pathlib import Path

svg, root, name = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
for size in (16, 22, 24, 32, 48, 64, 96, 128, 256):
    folder = root / "hicolor" / f"{size}x{size}" / "apps"
    folder.mkdir(parents=True, exist_ok=True)
    pix = GdkPixbuf.Pixbuf.new_from_file_at_size(svg, size, size)
    pix.savev(str(folder / f"{name}.png"), "png", [], [])
PY

# ---------------- Entrada de menú ----------------
if [[ "$TERM_BIN" == "gnome-terminal" ]]; then
    TERM_EXEC="gnome-terminal -- bash -lc '$DEST/androtools.sh'"
else
    TERM_EXEC="$TERM_BIN -e '$DEST/androtools.sh'"
fi

cat > "$DESKTOP_FILE" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Androtools
GenericName=Android Backup & Diagnostic Toolkit
Comment=Powered by Agdala 2026 — Telegram: https://t.me/Agdala10
Exec="$DEST/lanzar-androtools.sh"
Icon=$APP
Terminal=false
Categories=Utility;
Keywords=android;adb;backup;whatsapp;root;magisk;bloatware;development;system;
StartupNotify=true
Actions=terminal;backups;

[Desktop Action terminal]
Name=Abrir en terminal
Icon=utilities-terminal
Exec="$TERM_EXEC"

[Desktop Action backups]
Name=Abrir carpeta de backups
Icon=folder
Exec=xdg-open $HOME/android_backups
EOF
chmod 644 "$DESKTOP_FILE"
mkdir -p "$HOME/android_backups"

# ---------------- Comandos en PATH ----------------
ln -sf "$DEST/lanzar-androtools.sh" "$BIN_DIR/$APP"
ln -sf "$DEST/androtools.sh" "$BIN_DIR/androtools-cli"
ok "Comandos: $BIN_DIR/$APP  y  $BIN_DIR/androtools-cli"

# ---------------- Cachés por escritorio ----------------
info "Actualizando menús e iconos ($DE)…"
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$APPS_DIR" 2>/dev/null || true
command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -f -t "$ICON_ROOT/hicolor" >/dev/null 2>&1 || true
case "$DE" in
    "KDE Plasma")
        command -v kbuildsycoca6 >/dev/null 2>&1 && kbuildsycoca6 >/dev/null 2>&1 || true
        command -v kbuildsycoca5 >/dev/null 2>&1 && kbuildsycoca5 >/dev/null 2>&1 || true
        ok "Caché de KDE Plasma actualizada" ;;
    "GNOME"|"Unity"|"Pantheon")
        ok "Menú de $DE actualizado (update-desktop-database)" ;;
    *)
        ok "Menú de $DE actualizado (estándar XDG)" ;;
esac

# ---------------- Icono en el escritorio (opcional) ----------------
if [[ $DESKTOP_ICON -eq 1 && -d "$HOME/Desktop" ]]; then
    cp -f "$DESKTOP_FILE" "$HOME/Desktop/$APP.desktop"
    chmod +x "$HOME/Desktop/$APP.desktop"
    ok "Icono creado en $HOME/Desktop/$APP.desktop"
elif [[ $DESKTOP_ICON -eq 1 ]]; then
    warn "No existe $HOME/Desktop; se omite el icono de escritorio"
fi

cat <<EOF

${G}Androtools instalado correctamente${Z}
  Escritorio : $DE
  Aplicación : $DEST
  Menú       : $DESKTOP_FILE
  Icono      : $ICON_ROOT/hicolor/scalable/apps/$APP.svg (+ PNG)
  Comandos   : $APP (GUI)  •  androtools-cli (terminal)

Para abrirlo: busca "Androtools" en el menú o ejecuta:
  $BIN_DIR/$APP

Para desinstalar:
  bash $SRC/$(basename "${BASH_SOURCE[0]}") --uninstall${SCOPE:+ }${SCOPE:+--$SCOPE}
EOF
