"""Display page — brightness, overdrive, G-Sync."""

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw


class DisplayPage(Gtk.Box):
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

        # ── Brightness ────────────────────────────────────────────────
        bright_group = Adw.PreferencesGroup(title="Brightness")
        box.append(bright_group)

        bright_row = Adw.ActionRow(title="Screen Brightness")
        bright_row.add_prefix(Gtk.Image.new_from_icon_name("display-brightness-symbolic"))
        bright_row.set_subtitle("Adjust internal display brightness")

        bright_inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        bright_inner.set_valign(Gtk.Align.CENTER)
        bright_inner.set_size_request(220, -1)

        self.brightness_scale = Gtk.Scale.new_with_range(
            Gtk.Orientation.HORIZONTAL, 0, 100, 1
        )
        self.brightness_scale.set_draw_value(True)
        self.brightness_scale.set_value_pos(Gtk.PositionType.RIGHT)
        self.brightness_scale.connect("value-changed", self._on_brightness_changed)
        bright_inner.append(self.brightness_scale)
        bright_row.add_suffix(bright_inner)
        bright_group.add(bright_row)

        # ── Display Options ───────────────────────────────────────────
        display_group = Adw.PreferencesGroup(title="Display Options")
        box.append(display_group)

        self.overdrive_row = Adw.SwitchRow(
            title="Display Overdrive",
            subtitle="Reduce motion blur (may increase ghosting on some panels)"
        )
        self.overdrive_row.add_prefix(Gtk.Image.new_from_icon_name("view-refresh-symbolic"))
        self.overdrive_row.connect("notify::active", self._on_overdrive_toggled)
        display_group.add(self.overdrive_row)

        self.gsync_row = Adw.SwitchRow(
            title="G-Sync / Variable Refresh Rate",
            subtitle="Sync display refresh rate to GPU output"
        )
        self.gsync_row.add_prefix(Gtk.Image.new_from_icon_name("video-display-symbolic"))
        self.gsync_row.connect("notify::active", self._on_gsync_toggled)
        display_group.add(self.gsync_row)

        # ── Resolution / Refresh Rate (info) ─────────────────────────
        info_group = Adw.PreferencesGroup(
            title="Resolution and Refresh Rate",
            description="Use GNOME Display Settings to change resolution and refresh rate."
        )
        box.append(info_group)

        btn_row = Adw.ActionRow()
        open_display_btn = Gtk.Button(label="Open Display Settings")
        open_display_btn.set_valign(Gtk.Align.CENTER)
        open_display_btn.add_css_class("suggested-action")
        open_display_btn.connect("clicked", self._open_display_settings)
        btn_row.add_suffix(open_display_btn)
        info_group.add(btn_row)

    def _on_brightness_changed(self, scale):
        if self._updating:
            return
        cur, mx = self.backend.get_brightness()
        value = int(scale.get_value() * mx / 100)
        self.backend.set_brightness(value)

    def _on_overdrive_toggled(self, row, _param):
        if self._updating:
            return
        self.backend.set_display_overdrive(row.get_active())

    def _on_gsync_toggled(self, row, _param):
        if self._updating:
            return
        self.backend.set_gsync(row.get_active())

    def _open_display_settings(self, btn):
        import subprocess
        try:
            subprocess.Popen(["gnome-control-center", "display"])
        except Exception:
            pass

    def refresh(self):
        self._updating = True
        cur, mx = self.backend.get_brightness()
        pct = round(cur / max(mx, 1) * 100)
        self.brightness_scale.set_value(pct)
        self.overdrive_row.set_active(self.backend.get_display_overdrive())
        self.gsync_row.set_active(self.backend.get_gsync())
        self._updating = False
