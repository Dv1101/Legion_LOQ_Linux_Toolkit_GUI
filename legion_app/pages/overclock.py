"""Overclock page — CPU TDP sliders, GPU offsets, CPU boost."""

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw


class OverclockPage(Gtk.Box):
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
        clamp.set_maximum_size(820)
        scroll.set_child(clamp)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=24)
        box.set_margin_top(24)
        box.set_margin_bottom(24)
        box.set_margin_start(12)
        box.set_margin_end(12)
        clamp.set_child(box)

        # ── Caution banner ────────────────────────────────────────────
        warning = Adw.Banner(
            title="⚠ Overclocking may cause instability. Changes take effect immediately.",
        )
        warning.set_revealed(True)
        box.append(warning)

        # ── CPU Power Limits ──────────────────────────────────────────
        cpu_group = Adw.PreferencesGroup(title="CPU Power Limits (Intel RAPL)")
        box.append(cpu_group)

        # PL1
        pl1_row = Adw.ActionRow(
            title="PL1 — Long Duration TDP",
            subtitle="Sustained power limit (watts)",
        )
        pl1_row.add_prefix(Gtk.Image.new_from_icon_name("computer-symbolic"))
        pl1_inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        pl1_inner.set_valign(Gtk.Align.CENTER)
        pl1_inner.set_size_request(220, -1)
        self.pl1_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 10, 120, 1)
        self.pl1_scale.set_draw_value(True)
        self.pl1_scale.set_value_pos(Gtk.PositionType.RIGHT)
        self.pl1_scale.add_mark(45, Gtk.PositionType.BOTTOM, "45 W")
        self.pl1_scale.add_mark(65, Gtk.PositionType.BOTTOM, "65 W")
        pl1_inner.append(self.pl1_scale)
        pl1_row.add_suffix(pl1_inner)
        cpu_group.add(pl1_row)

        # PL2
        pl2_row = Adw.ActionRow(
            title="PL2 — Short Duration TDP (Boost)",
            subtitle="Peak/burst power limit (watts)",
        )
        pl2_row.add_prefix(Gtk.Image.new_from_icon_name("computer-symbolic"))
        pl2_inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        pl2_inner.set_valign(Gtk.Align.CENTER)
        pl2_inner.set_size_request(220, -1)
        self.pl2_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 10, 180, 1)
        self.pl2_scale.set_draw_value(True)
        self.pl2_scale.set_value_pos(Gtk.PositionType.RIGHT)
        self.pl2_scale.add_mark(80,  Gtk.PositionType.BOTTOM, "80 W")
        self.pl2_scale.add_mark(135, Gtk.PositionType.BOTTOM, "135 W")
        pl2_inner.append(self.pl2_scale)
        pl2_row.add_suffix(pl2_inner)
        cpu_group.add(pl2_row)

        # CPU Boost toggle
        self.cpu_boost_row = Adw.SwitchRow(
            title="CPU Boost (Turbo)",
            subtitle="Allow CPU to exceed base frequency",
        )
        self.cpu_boost_row.add_prefix(Gtk.Image.new_from_icon_name("applications-system-symbolic"))
        self.cpu_boost_row.connect("notify::active", self._on_cpu_boost_toggled)
        cpu_group.add(self.cpu_boost_row)

        # Apply CPU button inside an ActionRow
        apply_cpu_row = Adw.ActionRow()
        apply_cpu_btn = Gtk.Button(label="Apply CPU Limits")
        apply_cpu_btn.set_valign(Gtk.Align.CENTER)
        apply_cpu_btn.add_css_class("suggested-action")
        apply_cpu_btn.connect("clicked", self._on_apply_cpu)
        apply_cpu_row.add_suffix(apply_cpu_btn)
        cpu_group.add(apply_cpu_row)

        # ── GPU Overclock ─────────────────────────────────────────────
        gpu_group = Adw.PreferencesGroup(
            title="GPU Overclock",
            description="Requires nvidia-settings. These offsets are applied per-session.",
        )
        box.append(gpu_group)

        # GPU Core Offset
        core_row = Adw.ActionRow(
            title="GPU Core Clock Offset",
            subtitle="MHz offset (negative = undervolt)",
        )
        core_row.add_prefix(Gtk.Image.new_from_icon_name("video-display-symbolic"))
        core_inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        core_inner.set_valign(Gtk.Align.CENTER)
        core_inner.set_size_request(220, -1)
        self.gpu_core_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, -200, 300, 1)
        self.gpu_core_scale.set_draw_value(True)
        self.gpu_core_scale.set_value_pos(Gtk.PositionType.RIGHT)
        self.gpu_core_scale.add_mark(0, Gtk.PositionType.BOTTOM, "0")
        self.gpu_core_scale.set_value(0)
        core_inner.append(self.gpu_core_scale)
        core_row.add_suffix(core_inner)
        gpu_group.add(core_row)

        # GPU Memory Offset
        mem_row = Adw.ActionRow(
            title="GPU Memory Clock Offset",
            subtitle="MHz offset",
        )
        mem_row.add_prefix(Gtk.Image.new_from_icon_name("drive-removable-media-symbolic"))
        mem_inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        mem_inner.set_valign(Gtk.Align.CENTER)
        mem_inner.set_size_request(220, -1)
        self.gpu_mem_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, -1000, 2000, 10)
        self.gpu_mem_scale.set_draw_value(True)
        self.gpu_mem_scale.set_value_pos(Gtk.PositionType.RIGHT)
        self.gpu_mem_scale.add_mark(0, Gtk.PositionType.BOTTOM, "0")
        self.gpu_mem_scale.set_value(0)
        mem_inner.append(self.gpu_mem_scale)
        mem_row.add_suffix(mem_inner)
        gpu_group.add(mem_row)

        # Apply GPU button inside an ActionRow
        apply_gpu_row = Adw.ActionRow()
        apply_gpu_btn = Gtk.Button(label="Apply GPU OC")
        apply_gpu_btn.set_valign(Gtk.Align.CENTER)
        apply_gpu_btn.add_css_class("destructive-action")
        apply_gpu_btn.connect("clicked", self._on_apply_gpu)
        apply_gpu_row.add_suffix(apply_gpu_btn)
        gpu_group.add(apply_gpu_row)

    # ── Callbacks ─────────────────────────────────────────────────────

    def _on_cpu_boost_toggled(self, row, _param):
        if self._updating:
            return
        self.backend.set_cpu_boost(row.get_active())

    def _on_apply_cpu(self, btn):
        pl1 = int(self.pl1_scale.get_value())
        pl2 = int(self.pl2_scale.get_value())
        ok1 = self.backend.set_pl1(pl1)
        ok2 = self.backend.set_pl2(pl2)
        win = self.get_root()
        if ok1 and ok2:
            msg = f"CPU limits applied: PL1={pl1} W, PL2={pl2} W"
        else:
            msg = "Could not apply CPU limits (need root or Intel RAPL access)"
        toast = Adw.Toast(title=msg)
        if hasattr(win, "add_toast"):
            win.add_toast(toast)

    def _on_apply_gpu(self, _btn):
        core_offset = int(self.gpu_core_scale.get_value())
        mem_offset  = int(self.gpu_mem_scale.get_value())
        import subprocess
        try:
            subprocess.Popen([
                "nvidia-settings",
                f"[gpu:0]/GPUGraphicsClockOffsetAllPerformanceLevels={core_offset}",
                f"[gpu:0]/GPUMemoryTransferRateOffsetAllPerformanceLevels={mem_offset}",
            ])
            toast_text = f"GPU OC applied: core +{core_offset} MHz, mem +{mem_offset} MHz"
        except FileNotFoundError:
            toast_text = "nvidia-settings not found — GPU OC not applied."
        win = self.get_root()
        toast = Adw.Toast(title=toast_text)
        if hasattr(win, "add_toast"):
            win.add_toast(toast)

    def refresh(self):
        self._updating = True
        pl1 = self.backend.get_pl1()
        pl2 = self.backend.get_pl2()
        self.pl1_scale.set_value(max(10, min(pl1, 120)))
        self.pl2_scale.set_value(max(10, min(pl2, 180)))
        self.cpu_boost_row.set_active(self.backend.get_cpu_boost())
        self._updating = False
