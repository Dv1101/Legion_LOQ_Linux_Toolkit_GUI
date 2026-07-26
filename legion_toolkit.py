#!/usr/bin/env python3
"""
Legion / LOQ Linux Toolkit — GNOME Edition
===========================================
A native GNOME power management dashboard for Lenovo Legion and LOQ laptops.
Built with GTK4 + libadwaita.

Author  : Dhruv Varia <dhruvvaria1101@gmail.com>
Version : 1.1.0
License : Source-Available — see LICENSE file
"""

import sys
import os

# Ensure the app package is importable regardless of CWD
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw, GLib, Gio

from legion_app.window import LegionWindow
from legion_app.backend import LegionBackend
from legion_app.version import (
    APP_ID, APP_NAME, APP_VERSION, APP_AUTHOR, APP_EMAIL,
    APP_WEBSITE, APP_ISSUE_URL, APP_COPYRIGHT,
)


class LegionApplication(Adw.Application):
    def __init__(self):
        super().__init__(
            application_id=APP_ID,
            flags=Gio.ApplicationFlags.FLAGS_NONE,
        )
        self.backend = None
        self.win = None
        self.connect("activate", self.on_activate)
        self._setup_actions()

    def _setup_actions(self):
        # Quit
        quit_action = Gio.SimpleAction.new("quit", None)
        quit_action.connect("activate", lambda *_: self.quit())
        self.add_action(quit_action)
        self.set_accels_for_action("app.quit", ["<primary>q"])

        # About
        about_action = Gio.SimpleAction.new("about", None)
        about_action.connect("activate", self._on_about)
        self.add_action(about_action)

    def on_activate(self, app):
        # Only create once (handle re-activate from D-Bus)
        if self.win is not None:
            self.win.present()
            return
        self.backend = LegionBackend()
        self.win = LegionWindow(application=app, backend=self.backend)
        self.win.present()

    def _on_about(self, action, param):
        # Dynamically adapt name based on detected device
        brand = self.backend.get_device_brand() if self.backend else "Legion"
        app_name = f"Lenovo {brand} Linux Toolkit" if brand != "Unknown" else APP_NAME

        about = Adw.AboutDialog(
            application_name=app_name,
            application_icon="computer-laptop-symbolic",
            developer_name=APP_AUTHOR,
            version=APP_VERSION,
            website=APP_WEBSITE,
            issue_url=APP_ISSUE_URL,
            # Custom (Source-Available) licence text — no standard enum matches
            license_type=Gtk.License.CUSTOM,
            comments=(
                f"A native Linux power management dashboard for Lenovo {brand} laptops.\n\n"
                "Features: Power profiles · Fan control · RGB keyboard · Battery management\n"
                "OC (CPU/GPU) · Display overdrive · G-Sync · System toggles\n\n"
                f"Contact: {APP_EMAIL}"
            ),
            developers=[f"{APP_AUTHOR} <{APP_EMAIL}>"],
            # copyright string
            copyright=f"© 2025 {APP_AUTHOR}",
        )
        # Link the custom licence text
        about.set_license(
            "Source-Available Licence\n\n"
            "Permission is granted to view, run, and test this software for personal, "
            "non-commercial purposes only.\n\n"
            "You may NOT:\n"
            " • Distribute, sell, sublicense, or ship this software (in whole or in part)\n"
            "   without prior written consent from the author.\n"
            " • Use this software in any commercial product or service without a separate "
            "commercial licence agreement.\n\n"
            f"To obtain a commercial licence, contact: {APP_EMAIL}\n\n"
            f"© 2025 {APP_AUTHOR}. All rights reserved."
        )
        about.present(self.win)


def main():
    app = LegionApplication()
    return app.run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
