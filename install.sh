#!/usr/bin/env bash
# ============================================================
#  Legion / LOQ Linux Toolkit — Installer
#  Author : Dhruv Varia <dhruvvaria1101@gmail.com>
#  Version: 1.1.0
# ============================================================
set -euo pipefail

INSTALL_DIR="/opt/legion-loq-toolkit"
BIN_LINK="/usr/local/bin/legion-toolkit"
DESKTOP_DIR="/usr/share/applications"
ICON_DIR="/usr/share/icons/hicolor/128x128/apps"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_NAME="Legion / LOQ Linux Toolkit"

RED='\033[0;31m'
GRN='\033[0;32m'
YLW='\033[1;33m'
BLU='\033[0;34m'
NC='\033[0m'

banner() {
    echo -e "${BLU}"
    echo "╔══════════════════════════════════════════════════╗"
    echo "║   Legion / LOQ Linux Toolkit  —  Installer      ║"
    echo "║   Author: Dhruv Varia <dhruvvaria1101@gmail.com> ║"
    echo "╚══════════════════════════════════════════════════╝"
    echo -e "${NC}"
}

info()    { echo -e "${GRN}[INFO]${NC}  $*"; }
warn()    { echo -e "${YLW}[WARN]${NC}  $*"; }
error()   { echo -e "${RED}[ERROR]${NC} $*" >&2; }
section() { echo -e "\n${BLU}──── $* ────${NC}"; }

need_root() {
    if [[ $EUID -ne 0 ]]; then
        error "This installer must be run as root: sudo bash install.sh"
        exit 1
    fi
}

detect_distro() {
    if   command -v dnf  &>/dev/null; then echo "fedora"
    elif command -v pacman &>/dev/null; then echo "arch"
    elif command -v apt-get &>/dev/null; then echo "debian"
    elif command -v zypper &>/dev/null; then echo "opensuse"
    else echo "unknown"
    fi
}

install_deps() {
    local distro=$1
    section "Installing dependencies ($distro)"

    case "$distro" in
        fedora)
            dnf install -y \
                python3 \
                python3-gobject \
                python3-cairo \
                gtk4 \
                libadwaita \
                gdk-pixbuf2 \
                || true
            ;;
        arch)
            pacman -Sy --noconfirm \
                python \
                python-gobject \
                gtk4 \
                libadwaita \
                gdk-pixbuf2 \
                || true
            ;;
        debian)
            apt-get update -q
            apt-get install -y \
                python3 \
                python3-gi \
                python3-gi-cairo \
                gir1.2-gtk-4.0 \
                gir1.2-adw-1 \
                gir1.2-gdkpixbuf-2.0 \
                || true
            ;;
        opensuse)
            zypper install -y \
                python3 \
                python3-gobject \
                python3-gobject-cairo \
                typelib-1_0-Gtk-4_0 \
                typelib-1_0-Adw-1 \
                || true
            ;;
        *)
            warn "Unknown distro — skipping automatic dependency install."
            warn "Manually install: python3, python3-gi, gtk4, libadwaita"
            ;;
    esac
}

check_python_deps() {
    section "Checking Python dependencies"
    python3 -c "
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw, GdkPixbuf
print('  GTK4 + libadwaita + GdkPixbuf: OK')
" || {
        error "Python GTK4/Adwaita not importable after install."
        error "Please install manually and re-run."
        exit 1
    }
}

install_app() {
    section "Installing application to $INSTALL_DIR"

    # Copy app files
    mkdir -p "$INSTALL_DIR"
    cp -r "$SCRIPT_DIR/legion_app"    "$INSTALL_DIR/"
    cp -r "$SCRIPT_DIR/assets"        "$INSTALL_DIR/"
    cp    "$SCRIPT_DIR/legion_toolkit.py" "$INSTALL_DIR/"
    chmod 755 "$INSTALL_DIR/legion_toolkit.py"

    # Launcher script
    cat > "$BIN_LINK" <<LAUNCHER
#!/usr/bin/env bash
exec python3 "$INSTALL_DIR/legion_toolkit.py" "\$@"
LAUNCHER
    chmod 755 "$BIN_LINK"
    info "Launcher: $BIN_LINK"

    # Icon
    mkdir -p "$ICON_DIR"
    # Use the LOQ or Legion icon as the app icon (copy legion as default)
    cp "$SCRIPT_DIR/assets/legion_logo.png"  "$ICON_DIR/legion-loq-toolkit.png"
    info "Icon installed to $ICON_DIR"

    # .desktop file
    mkdir -p "$DESKTOP_DIR"
    cat > "$DESKTOP_DIR/legion-loq-toolkit.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Legion / LOQ Linux Toolkit
GenericName=Laptop Power Management
Comment=Power profiles, fan control, RGB, battery management for Legion/LOQ
Exec=$BIN_LINK
Icon=legion-loq-toolkit
Terminal=false
Categories=System;HardwareSettings;
Keywords=legion;loq;lenovo;power;fan;rgb;battery;overclock;
StartupNotify=true
StartupWMClass=legion-loq-toolkit
DESKTOP
    info "Desktop entry: $DESKTOP_DIR/legion-loq-toolkit.desktop"

    # Update icon cache
    if command -v gtk-update-icon-cache &>/dev/null; then
        gtk-update-icon-cache -f /usr/share/icons/hicolor/ 2>/dev/null || true
    fi
    if command -v update-desktop-database &>/dev/null; then
        update-desktop-database "$DESKTOP_DIR" 2>/dev/null || true
    fi
}

print_done() {
    echo ""
    echo -e "${GRN}╔══════════════════════════════════════════════════╗${NC}"
    echo -e "${GRN}║  Installation complete!                          ║${NC}"
    echo -e "${GRN}╚══════════════════════════════════════════════════╝${NC}"
    echo ""
    echo "  Run from terminal :  legion-toolkit"
    echo "  Run directly      :  python3 $INSTALL_DIR/legion_toolkit.py"
    echo "  Or look for it in GNOME app grid: '$APP_NAME'"
    echo ""
}

main() {
    banner
    need_root

    local distro
    distro=$(detect_distro)
    info "Detected distro family: $distro"

    install_deps "$distro"
    check_python_deps
    install_app
    print_done
}

main "$@"
