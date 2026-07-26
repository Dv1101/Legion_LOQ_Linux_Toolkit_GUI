"""System page — Fn Lock, Super Key, touchpad, camera toggles."""

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw


class SystemPage(Gtk.Box):
    def __init__(self, backend, **kwargs):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, **kwargs)
        self.backend = backend
        self._updating = False
        self._build()
        self.refresh()

    def _build(self):
        scroll = Gtk.ScrolledWindow(vexpand=True)
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.append(scroll)

        clamp = Adw.Clamp()
        clamp.set_maximum_size(800)
        scroll.set_child(clamp)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=24)
        box.set_margin_top(24)
        box.set_margin_bottom(24)
        box.set_margin_start(12)
        box.set_margin_end(12)
        clamp.set_child(box)

        # ── Input devices ─────────────────────────────────────────────
        input_group = Adw.PreferencesGroup(title="Input Devices")
        box.append(input_group)

        self.fn_lock_row = Adw.SwitchRow(
            title="Fn Lock",
            subtitle="When enabled, F-keys act as function keys by default"
        )
        self.fn_lock_row.add_prefix(Gtk.Image.new_from_icon_name("input-keyboard-symbolic"))
        self.fn_lock_row.connect("notify::active", self._on_fn_lock_toggled)
        input_group.add(self.fn_lock_row)

        self.super_key_row = Adw.SwitchRow(
            title="Super Key Lock",
            subtitle="Disable the Super (Windows) key"
        )
        self.super_key_row.add_prefix(Gtk.Image.new_from_icon_name("input-keyboard-symbolic"))
        self.super_key_row.connect("notify::active", self._on_super_key_toggled)
        input_group.add(self.super_key_row)

        self.touchpad_row = Adw.SwitchRow(
            title="Touchpad",
            subtitle="Enable or disable the built-in touchpad"
        )
        self.touchpad_row.add_prefix(Gtk.Image.new_from_icon_name("input-touchpad-symbolic"))
        self.touchpad_row.connect("notify::active", self._on_touchpad_toggled)
        input_group.add(self.touchpad_row)

        # ── Privacy ───────────────────────────────────────────────────
        privacy_group = Adw.PreferencesGroup(title="Privacy")
        box.append(privacy_group)

        self.camera_row = Adw.SwitchRow(
            title="Camera Power",
            subtitle="Enable or disable the built-in camera"
        )
        self.camera_row.add_prefix(Gtk.Image.new_from_icon_name("camera-photo-symbolic"))
        self.camera_row.connect("notify::active", self._on_camera_toggled)
        privacy_group.add(self.camera_row)

        # ── System info ───────────────────────────────────────────────
        info_group = Adw.PreferencesGroup(title="System Information")
        box.append(info_group)

        self._add_info_rows(info_group)

        # ── GNOME Settings shortcuts ──────────────────────────────────
        links_group = Adw.PreferencesGroup(title="GNOME Settings")
        box.append(links_group)

        for label, panel in [
            ("Power Settings", "power"),
            ("Display Settings", "display"),
            ("Privacy Settings", "privacy"),
        ]:
            row = Adw.ActionRow(title=label)
            row.set_activatable(True)
            row.add_suffix(Gtk.Image.new_from_icon_name("go-next-symbolic"))
            row._panel = panel
            row.connect("activated", self._open_gnome_settings)
            links_group.add(row)

    def _add_info_rows(self, group):
        import subprocess
        # Try to get device model
        try:
            model = open("/sys/class/dmi/id/product_name").read().strip()
        except Exception:
            model = "Unknown"
        try:
            vendor = open("/sys/class/dmi/id/sys_vendor").read().strip()
        except Exception:
            vendor = "Unknown"
        try:
            bios = open("/sys/class/dmi/id/bios_version").read().strip()
        except Exception:
            bios = "Unknown"

        for title, value in [
            ("Model", f"{vendor} {model}"),
            ("BIOS Version", bios),
        ]:
            row = Adw.ActionRow(title=title)
            row.add_suffix(Gtk.Label(label=value, xalign=1.0))
            row.get_last_child().add_css_class("dim-label")
            group.add(row)

    def _open_gnome_settings(self, row):
        import subprocess
        try:
            subprocess.Popen(["gnome-control-center", row._panel])
        except Exception:
            pass

    def _on_fn_lock_toggled(self, row, _param):
        if self._updating:
            return
        self.backend.set_fn_lock(row.get_active())

    def _on_super_key_toggled(self, row, _param):
        if self._updating:
            return
        self.backend.set_super_key_lock(row.get_active())

    def _on_touchpad_toggled(self, row, _param):
        if self._updating:
            return
        self.backend.set_touchpad(row.get_active())

    def _on_camera_toggled(self, row, _param):
        if self._updating:
            return
        self.backend.set_camera(row.get_active())

    def refresh(self):
        self._updating = True
        self.fn_lock_row.set_active(self.backend.get_fn_lock())
        self.super_key_row.set_active(self.backend.get_super_key_lock())
        self.touchpad_row.set_active(self.backend.get_touchpad())
        self.camera_row.set_active(self.backend.get_camera())
        self._updating = False
