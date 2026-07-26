"""Keyboard & RGB page — backlight brightness, per-zone RGB."""

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw, Gdk


ZONES = ["Zone 1 (Left)", "Zone 2 (Center-Left)", "Zone 3 (Center-Right)", "Zone 4 (Right)"]
EFFECTS = ["static", "breath", "wave", "hue", "off"]


class KeyboardPage(Gtk.Box):
    def __init__(self, backend, **kwargs):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, **kwargs)
        self.backend = backend
        self._updating = False
        self._zone_colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0)]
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

        # ── Backlight Brightness ──────────────────────────────────────
        backlight_group = Adw.PreferencesGroup(title="Keyboard Backlight")
        box.append(backlight_group)

        backlight_row = Adw.ActionRow(title="Backlight Level")
        backlight_row.add_prefix(Gtk.Image.new_from_icon_name("input-keyboard-symbolic"))

        self.backlight_combo = Gtk.DropDown.new_from_strings(["Off", "Low", "High"])
        self.backlight_combo.set_valign(Gtk.Align.CENTER)
        self.backlight_combo.connect("notify::selected", self._on_backlight_changed)
        backlight_row.add_suffix(self.backlight_combo)
        backlight_group.add(backlight_row)

        # ── RGB Zones ─────────────────────────────────────────────────
        rgb_group = Adw.PreferencesGroup(
            title="RGB Lighting Zones",
            description="Requires LegionAura (legionaura package). Changes apply per zone."
        )
        box.append(rgb_group)

        self.zone_rows = []
        for i, zone_name in enumerate(ZONES):
            row = self._make_zone_row(i, zone_name)
            rgb_group.add(row)

        # ── Effect preset ─────────────────────────────────────────────
        effect_group = Adw.PreferencesGroup(title="Effect (applies to all zones)")
        box.append(effect_group)

        effect_row = Adw.ActionRow(title="Lighting Effect")
        effect_row.add_prefix(Gtk.Image.new_from_icon_name("preferences-desktop-effects-symbolic"))
        self.effect_combo = Gtk.DropDown.new_from_strings([e.capitalize() for e in EFFECTS])
        self.effect_combo.set_valign(Gtk.Align.CENTER)
        effect_row.add_suffix(self.effect_combo)
        effect_group.add(effect_row)

        apply_btn_row = Adw.ActionRow()
        apply_btn = Gtk.Button(label="Apply RGB Settings")
        apply_btn.set_valign(Gtk.Align.CENTER)
        apply_btn.add_css_class("suggested-action")
        apply_btn.connect("clicked", self._on_apply_rgb)
        apply_btn_row.add_suffix(apply_btn)
        effect_group.add(apply_btn_row)

    def _make_zone_row(self, zone_idx: int, zone_name: str) -> Adw.ActionRow:
        row = Adw.ActionRow(title=zone_name)
        row.add_prefix(Gtk.Image.new_from_icon_name("preferences-desktop-appearance-symbolic"))

        color_btn = Gtk.ColorButton()
        color_btn.set_valign(Gtk.Align.CENTER)
        r, g, b = self._zone_colors[zone_idx]
        rgba = Gdk.RGBA()
        rgba.red = r / 255.0
        rgba.green = g / 255.0
        rgba.blue = b / 255.0
        rgba.alpha = 1.0
        color_btn.set_rgba(rgba)
        color_btn._zone_idx = zone_idx
        color_btn.connect("color-set", self._on_zone_color_set)
        row.add_suffix(color_btn)

        self.zone_rows.append((row, color_btn))
        return row

    def _on_zone_color_set(self, btn):
        idx = btn._zone_idx
        rgba = btn.get_rgba()
        self._zone_colors[idx] = (
            int(rgba.red * 255),
            int(rgba.green * 255),
            int(rgba.blue * 255),
        )

    def _on_backlight_changed(self, combo, _param):
        if self._updating:
            return
        level = combo.get_selected()
        self.backend.set_kbd_backlight(level)

    def _on_apply_rgb(self, btn):
        effect_idx = self.effect_combo.get_selected()
        effect = EFFECTS[effect_idx] if effect_idx < len(EFFECTS) else "static"
        for i, (r, g, b) in enumerate(self._zone_colors):
            self.backend.set_rgb_zone(i + 1, r, g, b, effect)

        win = self.get_root()
        toast = Adw.Toast(title="RGB settings applied")
        if hasattr(win, "add_toast"):
            win.add_toast(toast)

    def refresh(self):
        self._updating = True
        level = self.backend.get_kbd_backlight()
        self.backlight_combo.set_selected(min(level, 2))
        self._updating = False
