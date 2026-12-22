#!/bin/sh
# Wallora installer – installs into your home directory, no root needed.
#   ./install.sh               install or update
#   ./install.sh --uninstall   remove Wallora (your settings in ~/.config/wallora are kept)
set -eu

PREFIX="${PREFIX:-$HOME/.local}"
SHARE="$PREFIX/share/wallora"
BIN="$PREFIX/bin"
APPS="$PREFIX/share/applications"
ICONS="$PREFIX/share/icons/hicolor"
UNITS="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
UNIT="wallora-wallpaper@.service"
# KDE Plasma integration, off until it is switched on in Wallora's settings; the names are the IDs in metadata.json
KWIN_SCRIPT="$PREFIX/share/kwin/scripts/wallora"
PLASMA_WALLPAPER="$PREFIX/share/plasma/wallpapers/io.github.kuroamescript.wallora"
SOURCE=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)

info() { printf '%s\n' "$*"; }
warn() { printf 'warning: %s\n' "$*" >&2; }
have() { command -v "$1" >/dev/null 2>&1; }

refresh_menus() {
    have update-desktop-database && update-desktop-database "$APPS" >/dev/null 2>&1 || true
    have kbuildsycoca6 && kbuildsycoca6 >/dev/null 2>&1 || true
}

wallpaper_units() {
    systemctl --user list-units 'wallora-wallpaper@*' --all --plain --no-legend 2>/dev/null | awk '{print $1}'
}

if [ "${1:-}" = "--uninstall" ]; then
    if [ -f "$SHARE/src/wallora/kde.py" ]; then   # gives Plasma its own wallpapers back, if the integration is on
        PYTHONPATH="$SHARE/src" python3 -m wallora.kde >/dev/null 2>&1 ||
            warn "could not restore Plasma's wallpaper; choose one with a right-click on the desktop"
    fi
    if have systemctl; then
        for unit in $(wallpaper_units); do
            systemctl --user thaw "$unit" >/dev/null 2>&1 || true   # paused for a fullscreen app: can't be stopped
            systemctl --user disable --now "$unit" >/dev/null 2>&1 || true
        done
    fi
    rm -rf "$SHARE" "$KWIN_SCRIPT" "$PLASMA_WALLPAPER"
    rm -f "$BIN/wallora" "$APPS/wallora.desktop" "$UNITS/$UNIT" "$UNITS"/*.wants/wallora-wallpaper@*.service
    for size in 16 24 32 48 64 128 256 512; do rm -f "$ICONS/${size}x${size}/apps/wallora.png"; done
    have systemctl && systemctl --user daemon-reload || true
    refresh_menus
    info "Wallora was removed. Your settings are still in ${XDG_CONFIG_HOME:-$HOME/.config}/wallora."
    exit 0
fi

# --- requirements ------------------------------------------------------------
have python3 || { echo "error: python3 is required" >&2; exit 1; }
python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' || { echo "error: Python 3.10 or newer is required" >&2; exit 1; }
python3 -c 'import PyQt6.QtQuick, sys; from PyQt6.QtCore import QT_VERSION; sys.exit(QT_VERSION < 0x060900)' 2>/dev/null || {
    echo "error: PyQt6 with Qt Quick and Qt 6.9 or newer is required." >&2
    echo "       Arch:  sudo pacman -S python-pyqt6 qt6-declarative qt6-svg" >&2
    echo "       Other: python3 -m pip install --user 'PyQt6>=6.9'  (if your distribution's Qt is older)" >&2
    exit 1
}
if ! have wallora-renderer; then
    if have linux-wallpaperengine; then
        warn "using linux-wallpaperengine; install wallora-renderer for animated characters and more fixes:"
    else
        warn "no renderer found – Wallora needs wallora-renderer (recommended) or linux-wallpaperengine:"
    fi
    warn "  https://github.com/kuroamescript/wallora-renderer/releases"
fi
have ffprobe || warn "ffprobe (ffmpeg) was not found – resolution and length of video wallpapers won't be shown"
have systemctl || warn "systemd was not found – applied wallpapers won't start again after a reboot"

# --- files -------------------------------------------------------------------
rm -rf "$SHARE" "$KWIN_SCRIPT" "$PLASMA_WALLPAPER"
mkdir -p "$SHARE/bin" "$BIN" "$APPS" "$UNITS" "${KWIN_SCRIPT%/*}" "${PLASMA_WALLPAPER%/*}"
cp -R "$SOURCE/src" "$SHARE/src"
find "$SHARE" -name __pycache__ -type d -prune -exec rm -rf {} +
install -m 755 "$SOURCE/packaging/wallora-wallpaper" "$SHARE/bin/wallora-wallpaper"
cp -R "$SOURCE/packaging/kwin-script" "$KWIN_SCRIPT"
cp -R "$SOURCE/packaging/plasma-wallpaper" "$PLASMA_WALLPAPER"

cat > "$BIN/wallora" <<EOF
#!/bin/sh
PYTHONPATH="$SHARE/src\${PYTHONPATH:+:\$PYTHONPATH}" exec python3 -m wallora "\$@"
EOF
chmod 755 "$BIN/wallora"

sed "s|@LAUNCHER@|$BIN/wallora|" "$SOURCE/packaging/wallora.desktop" > "$APPS/wallora.desktop"
for size in 16 24 32 48 64 128 256 512; do
    install -Dm644 "$SOURCE/src/wallora/assets/wallora-$size.png" "$ICONS/${size}x${size}/apps/wallora.png"
done
sed "s|@RUNNER@|$SHARE/bin/wallora-wallpaper|" "$SOURCE/packaging/$UNIT" > "$UNITS/$UNIT"

if have systemctl; then
    systemctl --user daemon-reload || true
    for unit in $(wallpaper_units); do
        systemctl --user reset-failed "$unit" >/dev/null 2>&1 || true   # restarts count towards the start limit
        systemctl --user thaw "$unit" >/dev/null 2>&1 || true   # paused for a fullscreen app: can't be restarted
        systemctl --user try-restart "$unit" >/dev/null 2>&1 || true
    done
fi
refresh_menus

info "Wallora $(sed -n 's/^__version__ = "\(.*\)"/\1/p' "$SOURCE/src/wallora/__init__.py") is installed."
info "Start it from your application menu or run: $BIN/wallora"
