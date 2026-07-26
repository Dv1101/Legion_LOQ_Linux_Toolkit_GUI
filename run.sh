#!/usr/bin/env bash
# Legion Linux Toolkit — GNOME Edition
# Quick launcher script

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Check Python3 is available
if ! command -v python3 &>/dev/null; then
    echo "Error: python3 not found" >&2
    exit 1
fi

# Check PyGObject (gi) is available
python3 -c "import gi" 2>/dev/null || {
    echo "Error: python3-gi (PyGObject) not found. Install with:"
    echo "  sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1"
    echo "  (or: sudo pacman -S python-gobject gtk4 libadwaita)"
    exit 1
}

cd "$SCRIPT_DIR"
exec python3 "$SCRIPT_DIR/legion_toolkit.py" "$@"
