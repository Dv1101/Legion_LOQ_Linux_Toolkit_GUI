"""Home page — power profiles, live stats, GPU mode."""

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw, GLib


class HomePage(Gtk.Box):
    def __init__(self, backend, **kwargs):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, **kwargs)
        self.backend = backend
        self._block_toggles = False
        self._brand = backend.get_device_brand()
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

        # ── Power Profile Selector ────────────────────────────────────
        profile_group = Adw.PreferencesGroup(title="Power Profile")
        box.append(profile_group)

        profile_row = Adw.ActionRow(title="Active Profile")
        profile_row.set_subtitle("Select your power management profile")

        self.profile_buttons = {}
        profile_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        profile_box.set_valign(Gtk.Align.CENTER)

        profiles = [
            ("quiet",       "Quiet",       "weather-clear-night-symbolic"),
            ("balanced",    "Balanced",    "weather-overcast-symbolic"),
            ("performance", "Performance", "weather-storm-symbolic"),
            ("custom",      "Custom",      "emblem-system-symbolic"),
        ]

        first_btn = None
        for pid, plabel, _picon in profiles:
            btn = Gtk.ToggleButton(label=plabel)
            btn.set_tooltip_text(plabel)
            if first_btn:
                btn.set_group(first_btn)
            else:
                first_btn = btn
            btn._profile_id = pid
            btn.connect("toggled", self._on_profile_toggled, pid)
            btn.add_css_class("flat")
            profile_box.append(btn)
            self.profile_buttons[pid] = btn

        profile_row.add_suffix(profile_box)
        profile_group.add(profile_row)

        # ── Profile detail rows ───────────────────────────────────────
        cards_group = Adw.PreferencesGroup(title="Profiles")
        box.append(cards_group)

        for pid, pdesc, picon in [
            ("quiet",       "Low noise, power saving",                    "weather-clear-night-symbolic"),
            ("balanced",    "Best balance of performance and efficiency",  "weather-overcast-symbolic"),
            ("performance", "Maximum performance",                         "weather-storm-symbolic"),
        ]:
            row = Adw.ActionRow(title=pid.capitalize(), subtitle=pdesc)
            row.add_prefix(Gtk.Image.new_from_icon_name(picon))
            apply_btn = Gtk.Button(label="Apply")
            apply_btn.set_valign(Gtk.Align.CENTER)
            apply_btn.add_css_class("flat")
            apply_btn.connect("clicked", lambda _b, p=pid: self._apply_profile(p))
            row.add_suffix(apply_btn)
            cards_group.add(row)

        # ── Live Statistics ───────────────────────────────────────────
        stats_group = Adw.PreferencesGroup(title="Live Statistics")
        box.append(stats_group)

        # CPU row
        self.cpu_row = Adw.ActionRow(title="CPU")
        self.cpu_row.add_prefix(Gtk.Image.new_from_icon_name("computer-symbolic"))
        self.cpu_freq_label = Gtk.Label(label="— MHz")
        self.cpu_freq_label.add_css_class("dim-label")
        self.cpu_row.add_suffix(self.cpu_freq_label)
        self.cpu_temp_label = Gtk.Label(label="—°C")
        self.cpu_temp_label.add_css_class("dim-label")
        self.cpu_row.add_suffix(self.cpu_temp_label)
        self.cpu_usage_label = Gtk.Label(label="— %")
        self.cpu_usage_label.add_css_class("dim-label")
        self.cpu_row.add_suffix(self.cpu_usage_label)
        stats_group.add(self.cpu_row)

        # GPU row
        self.gpu_row = Adw.ActionRow(title="GPU")
        self.gpu_row.add_prefix(Gtk.Image.new_from_icon_name("video-display-symbolic"))
        self.gpu_temp_label = Gtk.Label(label="—°C")
        self.gpu_temp_label.add_css_class("dim-label")
        self.gpu_row.add_suffix(self.gpu_temp_label)
        self.gpu_usage_label = Gtk.Label(label="— %")
        self.gpu_usage_label.add_css_class("dim-label")
        self.gpu_row.add_suffix(self.gpu_usage_label)
        stats_group.add(self.gpu_row)

        # Battery row
        self.bat_row = Adw.ActionRow(title="Battery")
        self.bat_row.add_prefix(Gtk.Image.new_from_icon_name("battery-full-symbolic"))
        self.bat_label = Gtk.Label(label="—%")
        self.bat_label.add_css_class("dim-label")
        self.bat_row.add_suffix(self.bat_label)
        self.bat_status_label = Gtk.Label(label="Unknown")
        self.bat_status_label.add_css_class("dim-label")
        self.bat_row.add_suffix(self.bat_status_label)
        stats_group.add(self.bat_row)

        # ── GPU Mode (envycontrol) ────────────────────────────────────
        gpu_group = Adw.PreferencesGroup(
            title="GPU Mode",
            description="Requires reboot to take effect. Uses envycontrol.",
        )
        box.append(gpu_group)

        gpu_mode_row = Adw.ActionRow(title="Graphics Mode")
        gpu_mode_row.add_prefix(Gtk.Image.new_from_icon_name("video-display-symbolic"))
        self.gpu_mode_combo = Gtk.DropDown.new_from_strings(["hybrid", "integrated", "nvidia"])
        self.gpu_mode_combo.set_valign(Gtk.Align.CENTER)
        gpu_mode_row.add_suffix(self.gpu_mode_combo)
        gpu_group.add(gpu_mode_row)

        apply_gpu_btn = Gtk.Button(label="Apply GPU Mode")
        apply_gpu_btn.set_halign(Gtk.Align.START)
        apply_gpu_btn.add_css_class("suggested-action")
        apply_gpu_btn.connect("clicked", self._on_apply_gpu_mode)
        gpu_group.add(apply_gpu_btn)

        self._refresh_gpu_mode_combo()

    # ── Callbacks ────────────────────────────────────────────────────

    def _on_profile_toggled(self, btn, profile_id):
        if self._block_toggles:
            return
        if btn.get_active():
            self.backend.set_power_mode(profile_id)

    def _apply_profile(self, profile_id: str):
        self.backend.set_power_mode(profile_id)
        self._set_active_profile_btn(profile_id)

    def _set_active_profile_btn(self, profile_id: str):
        self._block_toggles = True
        btn = self.profile_buttons.get(profile_id)
        if btn:
            btn.set_active(True)
        self._block_toggles = False

    def _on_apply_gpu_mode(self, btn):
        modes = ["hybrid", "integrated", "nvidia"]
        idx = self.gpu_mode_combo.get_selected()
        mode = modes[idx] if idx < len(modes) else "hybrid"
        ok = self.backend.set_gpu_mode(mode)
        win = self.get_root()
        msg = f"GPU mode set to {mode}. Please reboot." if ok else "envycontrol not found or failed."
        toast = Adw.Toast(title=msg)
        if hasattr(win, "add_toast"):
            win.add_toast(toast)

    def _refresh_gpu_mode_combo(self):
        mode = self.backend.get_gpu_mode()
        modes = ["hybrid", "integrated", "nvidia"]
        try:
            self.gpu_mode_combo.set_selected(modes.index(mode))
        except ValueError:
            self.gpu_mode_combo.set_selected(0)

    def refresh(self):
        # Power mode
        mode = self.backend.get_power_mode()
        self._set_active_profile_btn(mode)

        # CPU
        cpu = self.backend.get_cpu_info()
        self.cpu_freq_label.set_text(f"{cpu['freq_mhz']} MHz" if cpu.get('freq_mhz') else "— MHz")
        self.cpu_temp_label.set_text(f"{cpu['temp_c']}°C" if cpu.get('temp_c') else "—°C")
        self.cpu_usage_label.set_text(f"{cpu['usage_percent']:.0f}%" if cpu.get('usage_percent') is not None else "— %")

        # GPU
        gpu = self.backend.get_gpu_info()
        self.gpu_temp_label.set_text(f"{gpu['temp_c']:.0f}°C" if gpu.get('temp_c') else "—°C")
        self.gpu_usage_label.set_text(f"{gpu['usage_percent']:.0f}%" if gpu.get('usage_percent') is not None else "— %")

        # Battery
        bat = self.backend.get_battery_info()
        if bat.get("available"):
            self.bat_label.set_text(f"{bat['capacity']}%")
            self.bat_status_label.set_text(bat.get("status", "Unknown"))
        else:
            self.bat_label.set_text("—%")
            self.bat_status_label.set_text("Not found")
