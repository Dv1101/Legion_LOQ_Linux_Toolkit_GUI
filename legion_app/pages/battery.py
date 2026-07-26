"""Battery page — live stats, charge modes, thresholds."""

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw, GLib


class BatteryPage(Gtk.Box):
    def __init__(self, backend, **kwargs):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, **kwargs)
        self.backend = backend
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

        # ── Battery Level Card ────────────────────────────────────────
        level_group = Adw.PreferencesGroup(title="Battery Status")
        box.append(level_group)

        # Large charge indicator
        charge_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        charge_box.set_margin_top(12)
        charge_box.set_margin_bottom(12)
        charge_box.set_halign(Gtk.Align.CENTER)

        self.charge_label = Gtk.Label()
        self.charge_label.add_css_class("title-1")
        charge_box.append(self.charge_label)

        self.charge_bar = Gtk.LevelBar()
        self.charge_bar.set_min_value(0)
        self.charge_bar.set_max_value(100)
        self.charge_bar.set_size_request(300, -1)
        charge_box.append(self.charge_bar)

        self.status_label = Gtk.Label()
        self.status_label.add_css_class("dim-label")
        charge_box.append(self.status_label)

        level_row = Adw.ActionRow()
        level_row.set_child(charge_box)
        level_group.add(level_row)

        # ── Stats Grid ────────────────────────────────────────────────
        stats_group = Adw.PreferencesGroup(title="Details")
        box.append(stats_group)

        self.health_row = Adw.ActionRow(title="Battery Health")
        self.health_row.add_prefix(Gtk.Image.new_from_icon_name("battery-good-symbolic"))
        self.health_val = Gtk.Label(label="—")
        self.health_val.add_css_class("dim-label")
        self.health_row.add_suffix(self.health_val)
        stats_group.add(self.health_row)

        self.voltage_row = Adw.ActionRow(title="Voltage")
        self.voltage_row.add_prefix(Gtk.Image.new_from_icon_name("battery-full-charging-symbolic"))
        self.voltage_val = Gtk.Label(label="—")
        self.voltage_val.add_css_class("dim-label")
        self.voltage_row.add_suffix(self.voltage_val)
        stats_group.add(self.voltage_row)

        self.power_row = Adw.ActionRow(title="Power Draw")
        self.power_row.add_prefix(Gtk.Image.new_from_icon_name("battery-caution-symbolic"))
        self.power_val = Gtk.Label(label="—")
        self.power_val.add_css_class("dim-label")
        self.power_row.add_suffix(self.power_val)
        stats_group.add(self.power_row)

        self.cycles_row = Adw.ActionRow(title="Charge Cycles")
        self.cycles_row.add_prefix(Gtk.Image.new_from_icon_name("view-refresh-symbolic"))
        self.cycles_val = Gtk.Label(label="—")
        self.cycles_val.add_css_class("dim-label")
        self.cycles_row.add_suffix(self.cycles_val)
        stats_group.add(self.cycles_row)

        self.temp_row = Adw.ActionRow(title="Temperature")
        self.temp_row.add_prefix(Gtk.Image.new_from_icon_name("temperature-symbolic"))
        self.temp_val = Gtk.Label(label="—")
        self.temp_val.add_css_class("dim-label")
        self.temp_row.add_suffix(self.temp_val)
        stats_group.add(self.temp_row)

        # ── Charge Modes ──────────────────────────────────────────────
        modes_group = Adw.PreferencesGroup(
            title="Charge Modes",
            description="Conservation mode keeps the battery at ~60% to extend longevity."
        )
        box.append(modes_group)

        self.conservation_row = Adw.SwitchRow(
            title="Conservation Mode",
            subtitle="Limit charging to ~60% for battery longevity"
        )
        self.conservation_row.add_prefix(Gtk.Image.new_from_icon_name("battery-level-60-symbolic"))
        self.conservation_row.connect("notify::active", self._on_conservation_toggled)
        modes_group.add(self.conservation_row)

        self.rapid_charge_row = Adw.SwitchRow(
            title="Rapid Charge",
            subtitle="Charge to full faster (may generate more heat)"
        )
        self.rapid_charge_row.add_prefix(Gtk.Image.new_from_icon_name("battery-full-charging-symbolic"))
        self.rapid_charge_row.connect("notify::active", self._on_rapid_charge_toggled)
        modes_group.add(self.rapid_charge_row)

        self._updating = False

    def _on_conservation_toggled(self, row, _param):
        if self._updating:
            return
        self.backend.set_conservation_mode(row.get_active())

    def _on_rapid_charge_toggled(self, row, _param):
        if self._updating:
            return
        self.backend.set_rapid_charge(row.get_active())

    def refresh(self):
        self._updating = True
        bat = self.backend.get_battery_info()
        if bat.get("available"):
            cap = bat.get("capacity", 0)
            self.charge_label.set_text(f"{cap}%")
            self.charge_bar.set_value(cap)
            self.status_label.set_text(bat.get("status", "Unknown"))

            health = bat.get("health", 0)
            self.health_val.set_text(f"{health}%")

            voltage = bat.get("voltage", 0)
            self.voltage_val.set_text(f"{voltage:.2f} V")

            power = bat.get("power_now", 0)
            self.power_val.set_text(f"{power:.1f} W")

            cycles = bat.get("cycles", "N/A")
            self.cycles_val.set_text(str(cycles))

            temp = bat.get("temp")
            self.temp_val.set_text(f"{temp}°C" if temp is not None else "N/A")

            self.conservation_row.set_active(bat.get("conservation", False))
            self.rapid_charge_row.set_active(bat.get("rapid_charge", False))
        else:
            self.charge_label.set_text("—")
            self.status_label.set_text("Battery not detected")
            self.charge_bar.set_value(0)

        self._updating = False
