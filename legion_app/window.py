"""
Main window for the Legion / LOQ Linux Toolkit — GNOME Edition.
Uses Adw.NavigationSplitView for sidebar + content layout.
Adapts branding (logo, title, colours) based on detected device.
"""

import os
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw, GLib, GObject, Gio, GdkPixbuf

from .pages.home import HomePage
from .pages.battery import BatteryPage
from .pages.fan import FanPage
from .pages.display import DisplayPage
from .pages.keyboard import KeyboardPage
from .pages.system import SystemPage
from .pages.overclock import OverclockPage

# Asset directory is <project_root>/assets/
_ASSET_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")


def _asset(name: str) -> str:
    return os.path.join(_ASSET_DIR, name)


class LegionWindow(Adw.ApplicationWindow):
    def __init__(self, backend, **kwargs):
        super().__init__(**kwargs)
        self.backend = backend

        brand = backend.get_device_brand()        # "Legion", "LOQ", or "Unknown"
        model = backend.get_device_model()

        # Window title adapts to brand
        title = f"Lenovo {brand} Linux Toolkit" if brand != "Unknown" else "Legion / LOQ Linux Toolkit"
        self.set_title(title)
        self.set_default_size(960, 700)
        self.set_size_request(640, 480)

        self._brand = brand
        self._model = model
        self._build_ui()
        self._start_refresh()

    # ── UI construction ────────────────────────────────────────────────

    def _build_ui(self):
        self.split_view = Adw.NavigationSplitView()
        self.split_view.set_min_sidebar_width(230)
        self.split_view.set_max_sidebar_width(270)

        # ── Sidebar ───────────────────────────────────────────────────
        sidebar_nav = Adw.NavigationPage(title="Menu")
        sidebar_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)

        sidebar_header = Adw.HeaderBar()
        sidebar_header.add_css_class("flat")

        menu = self._build_menu()
        menu_btn = Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu)
        menu_btn.add_css_class("flat")
        sidebar_header.pack_end(menu_btn)
        sidebar_box.append(sidebar_header)

        # ── Brand logo + model label ──────────────────────────────────
        brand_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        brand_box.set_margin_start(12)
        brand_box.set_margin_end(12)
        brand_box.set_margin_top(8)
        brand_box.set_margin_bottom(8)

        logo_file = _asset("loq_logo.png") if self._brand == "LOQ" else _asset("legion_logo.png")
        if os.path.exists(logo_file):
            try:
                pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(logo_file, 120, 48, True)
                logo_img = Gtk.Image.new_from_pixbuf(pixbuf)
                logo_img.set_halign(Gtk.Align.CENTER)
                brand_box.append(logo_img)
            except Exception:
                pass  # logo unavailable — skip silently

        if self._model and self._model not in ("Unknown", "Unknown Unknown", ""):
            model_label = Gtk.Label(label=self._model)
            model_label.add_css_class("caption")
            model_label.add_css_class("dim-label")
            model_label.set_wrap(True)
            model_label.set_max_width_chars(22)
            model_label.set_halign(Gtk.Align.CENTER)
            brand_box.append(model_label)

        sidebar_box.append(brand_box)

        sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        sep.set_margin_start(8)
        sep.set_margin_end(8)
        sep.set_margin_bottom(4)
        sidebar_box.append(sep)

        # ── Driver status banner ──────────────────────────────────────
        self.driver_banner = Adw.Banner(
            title="Driver not detected — some features unavailable"
        )
        if not self.backend.is_available():
            self.driver_banner.set_revealed(True)
        sidebar_box.append(self.driver_banner)

        # ── Navigation list ───────────────────────────────────────────
        self.nav_list = Gtk.ListBox()
        self.nav_list.add_css_class("navigation-sidebar")
        self.nav_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.nav_list.connect("row-selected", self._on_nav_selected)

        scroll = Gtk.ScrolledWindow(vexpand=True)
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_child(self.nav_list)
        sidebar_box.append(scroll)

        sidebar_nav.set_child(sidebar_box)
        self.split_view.set_sidebar(sidebar_nav)

        # ── Content pages ─────────────────────────────────────────────
        self.pages = {}
        self.content_nav = Adw.NavigationPage(title="Home")
        self.content_stack = Gtk.Stack()
        self.content_stack.set_transition_type(Gtk.StackTransitionType.SLIDE_LEFT_RIGHT)
        self.content_stack.set_vexpand(True)

        page_specs = [
            ("home",      "Home",          "go-home-symbolic",               HomePage),
            ("battery",   "Battery",       "battery-full-symbolic",          BatteryPage),
            ("fan",       "Fan Control",   "temperature-symbolic",           FanPage),
            ("display",   "Display",       "video-display-symbolic",         DisplayPage),
            ("keyboard",  "Keyboard + RGB","input-keyboard-symbolic",        KeyboardPage),
            ("system",    "System",        "applications-system-symbolic",   SystemPage),
            ("overclock", "Overclock",     "dialog-warning-symbolic",        OverclockPage),
        ]

        for page_id, label, icon, PageClass in page_specs:
            page = PageClass(backend=self.backend)
            self.pages[page_id] = page
            self.content_stack.add_named(page, page_id)
            row = self._make_nav_row(label, icon, page_id)
            self.nav_list.append(row)

        content_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.content_header = Adw.HeaderBar()
        content_box.append(self.content_header)
        content_box.append(self.content_stack)
        self.content_nav.set_child(content_box)
        self.split_view.set_content(self.content_nav)

        # Select first row
        self.nav_list.select_row(self.nav_list.get_row_at_index(0))
        self.set_content(self.split_view)

    # ── Helpers ───────────────────────────────────────────────────────

    def _build_menu(self) -> Gio.Menu:
        menu = Gio.Menu()
        menu.append("About", "app.about")
        menu.append("Quit", "app.quit")
        return menu

    def _make_nav_row(self, label: str, icon: str, page_id: str) -> Adw.ActionRow:
        row = Adw.ActionRow()
        row.set_title(label)
        row.add_prefix(Gtk.Image.new_from_icon_name(icon))
        row._page_id = page_id
        row.set_activatable(True)
        return row

    # ── Event handlers ────────────────────────────────────────────────

    def _on_nav_selected(self, listbox, row):
        if row is None:
            return
        page_id = getattr(row, "_page_id", "home")
        self.content_stack.set_visible_child_name(page_id)
        titles = {
            "home":      "Home",
            "battery":   "Battery",
            "fan":       "Fan Control",
            "display":   "Display",
            "keyboard":  "Keyboard + RGB",
            "system":    "System",
            "overclock": "Overclock",
        }
        self.content_nav.set_title(titles.get(page_id, ""))
        self.split_view.set_show_content(True)

    def _start_refresh(self):
        """Refresh the current page's live data every 3 seconds."""
        GLib.timeout_add_seconds(3, self._refresh_tick)

    def _refresh_tick(self) -> bool:
        current_id = self.content_stack.get_visible_child_name()
        page = self.pages.get(current_id)
        if page and hasattr(page, "refresh"):
            try:
                page.refresh()
            except Exception:
                pass  # never crash the timer
        return True  # keep repeating
