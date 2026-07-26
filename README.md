# Lenovo Legion / LOQ Linux Toolkit — GNOME Edition

> A native GNOME power-management dashboard for **Lenovo Legion** and **Lenovo LOQ** laptops.
> Built with **Python 3 · GTK4 · libadwaita**.

**Author:** Dhruv Varia · [dhruvvaria1101@gmail.com](mailto:dhruvvaria1101@gmail.com)  
**Version:** 1.1.0  
**Licence:** Source-Available (see [LICENSE](LICENSE))

---

## ✨ Features

| Page | What you can do |
|------|----------------|
| **Home** | Switch power profiles (Quiet / Balanced / Performance / Custom), live CPU + GPU + battery stats, GPU mode via `envycontrol` |
| **Battery** | Live charge %, health, voltage, power draw, charge cycles, temperature; Conservation Mode & Rapid Charge toggles |
| **Fan Control** | Real-time RPM readout per fan, Full Speed toggle, driver status indicators |
| **Display** | Brightness slider, Display Overdrive, G-Sync / VRR toggle, quick-link to GNOME Display Settings |
| **Keyboard + RGB** | Keyboard backlight level, 4-zone RGB colour pickers, lighting effect (Static / Breath / Wave / Hue / Off) via LegionAura |
| **System** | Fn Lock, Super Key Lock, Touchpad, Camera privacy toggle; device model + BIOS info; quick-links to GNOME Settings |
| **Overclock** | CPU TDP sliders (PL1 / PL2) via Intel RAPL, CPU Boost toggle, GPU core + memory clock offsets via `nvidia-settings` |

### Device Support
- Automatically detects **Legion** vs **LOQ** from DMI data and adapts the logo, title, and branding.
- Hardware backend: requires the `legion_laptop` kernel module (LenovoLegionLinux project) and/or `ideapad_acpi`.

---

## 🖥️ Requirements

### Runtime
| Package | Purpose |
|---------|---------|
| `python3` ≥ 3.10 | Interpreter |
| `python3-gi` | PyGObject bindings |
| `gir1.2-gtk-4.0` | GTK4 |
| `gir1.2-adw-1` | libadwaita |
| `python3-gi-cairo` | Cairo rendering |

### Optional (enhanced features)
| Package | Feature |
|---------|---------|
| `lenovolegionlinux-dkms` | Full hardware control (power modes, fan curves, RGB) |
| `envycontrol` | GPU mode switching |
| `legionaura` | RGB zone control |
| `nvidia-settings` | GPU overclock |

### Install on Debian / Ubuntu / Pop!_OS
```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1
```

### Install on Arch / CachyOS / Manjaro
```bash
sudo pacman -S python-gobject gtk4 libadwaita
```

---

## 🚀 Running

```bash
git clone https://github.com/dhruvvaria/legion-loq-linux-toolkit
cd legion-loq-linux-toolkit
python3 legion_toolkit.py
```

Or use the launcher script:
```bash
bash run.sh
```

---

## 📁 Project Structure

```
legion-loq-linux-toolkit/
├── legion_toolkit.py          # Entry point — Adw.Application subclass
├── run.sh                     # Shell launcher with dependency check
├── legion-toolkit.desktop     # XDG desktop integration
├── LICENSE                    # Source-Available licence
├── README.md                  # This file
├── assets/
│   ├── legion_logo.png        # Legion brand logo (used in sidebar)
│   └── loq_logo.png           # LOQ brand logo (used in sidebar)
└── legion_app/
    ├── __init__.py
    ├── version.py             # Centralised version + changelog
    ├── backend.py             # Hardware abstraction (sysfs / subprocess)
    ├── window.py              # Main Adw.ApplicationWindow + navigation
    └── pages/
        ├── home.py            # Power profiles + live stats
        ├── battery.py         # Battery info + charge modes
        ├── fan.py             # Fan RPM + full-speed toggle
        ├── display.py         # Brightness + overdrive + G-Sync
        ├── keyboard.py        # Backlight + 4-zone RGB
        ├── system.py          # System toggles + GNOME links
        └── overclock.py       # CPU TDP + GPU OC sliders
```

---

## 🔧 Architecture

All hardware interaction goes through `legion_app/backend.py` (`LegionBackend`), which:

1. Reads/writes **sysfs** nodes directly where permissions allow.
2. Falls back to **pkexec** for privileged writes (polkit policy required for full functionality).
3. Uses **subprocess** for external tools (`envycontrol`, `legionaura`, `nvidia-settings`, `nvidia-smi`).

The UI layer (`window.py` + `pages/`) never accesses hardware directly — it only calls backend methods and updates widgets on the result.

---

## 🤝 Contributing

Pull requests and issues are welcome for **bug fixes** and **hardware compatibility improvements**.

Please read the [LICENSE](LICENSE) before contributing — by submitting a PR you agree your
contribution may be included under the same terms.

**Contact:** [dhruvvaria1101@gmail.com](mailto:dhruvvaria1101@gmail.com)

---

## ⚠️ Disclaimer

- Overclocking, undervolting, and power-limit changes may void your warranty or cause instability.
- This software is provided **as-is** with **no warranty** (see [LICENSE](LICENSE)).
- Lenovo, Legion, and LOQ are trademarks of Lenovo Group Ltd. This project is not affiliated with or endorsed by Lenovo.

---

## 📋 Licence

**Source-Available** — you may view, run, and test this software for personal use.  
**Redistribution or commercial use requires written consent from the author.**  
See [LICENSE](LICENSE) for full terms.

© 2025 Dhruv Varia · [dhruvvaria1101@gmail.com](mailto:dhruvvaria1101@gmail.com)
