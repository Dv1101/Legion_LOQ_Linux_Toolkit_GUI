"""Fan control page — RPM indicators, speed modes."""

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw


class FanPage(Gtk.Box):
    def __init__(self, backend, **kwargs):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, **kwargs)
        self.backend = backend
        self._fan_rows: dict = {}   # name -> (Adw.ActionRow, Gtk.LevelBar, Gtk.Label)
        self._updating = False
        self._build()
        self.refresh()

    def _build(self):
        scroll = Gtk.ScrolledWindow(vexpand=True)
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.append(scroll)

        clamp = Adw.Clamp()
        clamp.set_maximum_size(820)
        scroll.set_child(clamp)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=24)
        box.set_margin_top(24)
        box.set_margin_bottom(24)
        box.set_margin_start(12)
        box.set_margin_end(12)
        clamp.set_child(box)

        # ── Fan Speed Indicators ──────────────────────────────────────
        self.fans_group = Adw.PreferencesGroup(title="Fan Speeds")
        box.append(self.fans_group)

        # Placeholder row shown when no fans detected
        self._no_fans_row = Adw.ActionRow(
            title="No fans detected",
            subtitle="Make sure the legion_laptop driver is loaded",
        )
        self._no_fans_row.add_prefix(Gtk.Image.new_from_icon_name("dialog-information-symbolic"))
        self.fans_group.add(self._no_fans_row)
        self._no_fans_shown = True

        # ── Fan Control Modes ─────────────────────────────────────────
        modes_group = Adw.PreferencesGroup(title="Fan Control")
        box.append(modes_group)

        self.full_speed_row = Adw.SwitchRow(
            title="Full Speed Mode",
            subtitle="Run all fans at maximum RPM (ignores thermal profile)",
        )
        self.full_speed_row.add_prefix(Gtk.Image.new_from_icon_name("temperature-symbolic"))
        self.full_speed_row.connect("notify::active", self._on_full_speed_toggled)
        modes_group.add(self.full_speed_row)

        # ── Driver Status ─────────────────────────────────────────────
        driver_group = Adw.PreferencesGroup(title="Driver Status")
        box.append(driver_group)

        status = self.backend.get_driver_status()
        entries = [
            ("legion_laptop module",  "legion_laptop"),
            ("Device bound",          "bound"),
            ("ideapad_acpi",          "ideapad"),
        ]
        for label, key in entries:
            loaded = status.get(key, False)
            row = Adw.ActionRow(title=label)
            icon_name = "emblem-ok-symbolic" if loaded else "dialog-warning-symbolic"
            img = Gtk.Image.new_from_icon_name(icon_name)
            img.add_css_class("success" if loaded else "warning")
            row.add_prefix(img)
            state_lbl = Gtk.Label(label="Loaded" if loaded else "Not loaded")
            state_lbl.add_css_class("dim-label")
            row.add_suffix(state_lbl)
            driver_group.add(row)

    def _on_full_speed_toggled(self, row, _param):
        if self._updating:
            return
        self.backend.set_fan_full_speed(row.get_active())

    def _update_fan_rows(self, fans: dict):
        if not fans:
            # Show placeholder
            if not self._no_fans_shown:
                self.fans_group.add(self._no_fans_row)
                self._no_fans_shown = True
            return

        # Hide placeholder once we have real fans
        if self._no_fans_shown:
            self.fans_group.remove(self._no_fans_row)
            self._no_fans_shown = False

        for name, rpm in fans.items():
            if name in self._fan_rows:
                _row, bar, lbl = self._fan_rows[name]
                lbl.set_text(f"{rpm} RPM")
                bar.set_value(min(rpm, 6000))
            else:
                row = Adw.ActionRow(title=name)
                row.add_prefix(Gtk.Image.new_from_icon_name("temperature-symbolic"))

                vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
                vbox.set_valign(Gtk.Align.CENTER)

                bar = Gtk.LevelBar()
                bar.set_min_value(0)
                bar.set_max_value(6000)
                bar.set_size_request(160, -1)
                bar.set_value(min(rpm, 6000))
                vbox.append(bar)

                lbl = Gtk.Label(label=f"{rpm} RPM")
                lbl.add_css_class("dim-label")
                lbl.set_xalign(0)
                vbox.append(lbl)

                row.add_suffix(vbox)
                self.fans_group.add(row)
                self._fan_rows[name] = (row, bar, lbl)

    def refresh(self):
        self._updating = True
        info = self.backend.get_fan_info()
        self._update_fan_rows(info.get("fans", {}))
        self.full_speed_row.set_active(info.get("full_speed", False))
        self._updating = False
