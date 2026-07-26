"""
Legion Linux Toolkit — Hardware Backend
Abstracts all sysfs/subprocess calls for Legion hardware control.
Gracefully degrades when hardware or drivers are not available.
"""

import os
import glob
import subprocess
import time
from pathlib import Path
from typing import Optional

LEGION_SYS_BASEPATH = "/sys/module/legion_laptop/drivers/platform:legion/legion"
IDEAPAD_SYS_BASEPATH = "/sys/bus/platform/drivers/ideapad_acpi/VPC2004:00"
BATTERY_SYS_PATH = "/sys/class/power_supply/BAT0"
BATTERY_SYS_PATH1 = "/sys/class/power_supply/BAT1"
HWMON_PATH = "/sys/class/hwmon"
BACKLIGHT_PATH = "/sys/class/backlight"

_POWERMODE_MAP = {1: "quiet", 2: "balanced", 3: "performance", 255: "custom"}
_POWERMODE_MAP_REV = {"quiet": 1, "balanced": 2, "performance": 3, "custom": 255}


def _pkexec(cmd: list) -> tuple[bool, str]:
    try:
        r = subprocess.run(
            ["pkexec"] + cmd, capture_output=True, text=True, timeout=30
        )
        if r.returncode == 0:
            return True, r.stdout.strip()
        return False, (r.stderr or r.stdout or "unknown error").strip()[:200]
    except Exception as e:
        return False, str(e)[:200]


def _read_sysfs(path: str, default: str = "0") -> str:
    try:
        return Path(path).read_text().strip()
    except Exception:
        return default


def _write_sysfs(path: str, value: str) -> bool:
    try:
        Path(path).write_text(value + "\n")
        return True
    except PermissionError:
        helper = "/usr/lib/legion-toolkit/legion-helper.sh"
        if Path(helper).exists():
            return _pkexec([helper, path, str(value)])[0]
        ok, _ = _pkexec(["sh", "-c", f"echo '{value}' > {path}"])
        return ok
    except Exception:
        return False


def _run_command(cmd: list) -> tuple[bool, str]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        return r.returncode == 0, (r.stdout + r.stderr).strip()
    except Exception as e:
        return False, str(e)


class LegionBackend:
    """Hardware abstraction layer for Legion/LOQ laptops."""

    def __init__(self):
        self._battery_path = self._find_battery()
        self._hwmon_path = self._find_legion_hwmon()
        # Detect device once at startup
        self._device_info = self._detect_device()

    # ── Device detection ─────────────────────────────────────────────

    def _detect_device(self) -> dict:
        """Detect whether this is a Legion or LOQ device."""
        try:
            vendor = Path("/sys/class/dmi/id/sys_vendor").read_text().strip()
        except Exception:
            vendor = "Unknown"
        try:
            product = Path("/sys/class/dmi/id/product_name").read_text().strip()
        except Exception:
            product = "Unknown"
        try:
            bios = Path("/sys/class/dmi/id/bios_version").read_text().strip()
        except Exception:
            bios = "Unknown"
        try:
            product_family = Path("/sys/class/dmi/id/product_family").read_text().strip()
        except Exception:
            product_family = ""

        p_upper = product.upper()
        f_upper = product_family.upper()

        if "LOQ" in p_upper or "LOQ" in f_upper:
            brand = "LOQ"
        elif "LEGION" in p_upper or "LEGION" in f_upper:
            brand = "Legion"
        else:
            # Fallback: if legion_laptop module is loaded, assume Legion
            brand = "Legion" if self.is_lll_loaded() else "Unknown"

        return {
            "brand": brand,         # "Legion", "LOQ", or "Unknown"
            "vendor": vendor,
            "product": product,
            "product_family": product_family,
            "bios": bios,
        }

    def get_device_brand(self) -> str:
        """Return 'Legion', 'LOQ', or 'Unknown'."""
        return self._device_info.get("brand", "Legion")

    def get_device_model(self) -> str:
        """Return full model string e.g. 'Lenovo Legion 5 Pro 16ARH7H'."""
        v = self._device_info.get("vendor", "")
        p = self._device_info.get("product", "")
        return f"{v} {p}".strip() if (v and v != "Unknown") else p

    def get_device_info(self) -> dict:
        return self._device_info.copy()

    # ── Driver detection ──────────────────────────────────────────────

    def is_lll_loaded(self) -> bool:
        return Path("/sys/module/legion_laptop").exists()

    def is_lll_device_bound(self) -> bool:
        try:
            for p in Path(LEGION_SYS_BASEPATH).parent.iterdir():
                return True
        except Exception:
            pass
        return Path(LEGION_SYS_BASEPATH).exists()

    def is_available(self) -> bool:
        return self.is_lll_loaded() or Path(IDEAPAD_SYS_BASEPATH).exists()

    def get_driver_status(self) -> dict:
        return {
            "legion_laptop": self.is_lll_loaded(),
            "bound": self.is_lll_device_bound(),
            "ideapad": Path(IDEAPAD_SYS_BASEPATH).exists(),
        }

    # ── Power modes ───────────────────────────────────────────────────

    def get_power_mode(self) -> str:
        """Get current power mode: quiet/balanced/performance/custom."""
        # Try Legion sysfs
        path = f"{LEGION_SYS_BASEPATH}/powermode"
        if Path(path).exists():
            try:
                val = int(_read_sysfs(path, "2"))
                return _POWERMODE_MAP.get(val, "balanced")
            except ValueError:
                pass
        # Try platform_profile
        profile_path = "/sys/firmware/acpi/platform_profile"
        if Path(profile_path).exists():
            val = _read_sysfs(profile_path, "balanced")
            mapping = {
                "low-power": "quiet",
                "balanced": "balanced",
                "balanced-performance": "performance",
                "performance": "performance",
            }
            return mapping.get(val, "balanced")
        return "balanced"

    def set_power_mode(self, mode: str) -> bool:
        """Set power mode."""
        val = _POWERMODE_MAP_REV.get(mode, 2)
        path = f"{LEGION_SYS_BASEPATH}/powermode"
        if _write_sysfs(path, str(val)):
            return True
        # Fallback to platform_profile
        mapping = {
            "quiet": "low-power",
            "balanced": "balanced",
            "performance": "performance",
            "custom": "balanced",
        }
        return _write_sysfs("/sys/firmware/acpi/platform_profile", mapping.get(mode, "balanced"))

    def get_available_power_modes(self) -> list[str]:
        return ["quiet", "balanced", "performance", "custom"]

    # ── Battery ───────────────────────────────────────────────────────

    def _find_battery(self) -> Optional[str]:
        for p in [BATTERY_SYS_PATH, BATTERY_SYS_PATH1]:
            if Path(p).exists():
                return p
        # Search for any battery
        for bat in glob.glob("/sys/class/power_supply/BAT*"):
            return bat
        return None

    def get_battery_info(self) -> dict:
        p = self._battery_path
        if not p:
            return {"available": False}

        def rb(name, default="0"):
            return _read_sysfs(f"{p}/{name}", default)

        capacity = rb("capacity", "0")
        status = rb("status", "Unknown")
        try:
            capacity_now = int(rb("energy_now", "0"))
            capacity_full = int(rb("energy_full", "1"))
            capacity_full_design = int(rb("energy_full_design", "1"))
            health = round(capacity_full / max(capacity_full_design, 1) * 100, 1)
            voltage = round(int(rb("voltage_now", "0")) / 1_000_000, 2)
            power_now = round(int(rb("power_now", "0")) / 1_000_000, 2)
        except Exception:
            capacity_now = capacity_full = capacity_full_design = 0
            health = voltage = power_now = 0

        cycles = rb("cycle_count", "N/A")
        temp_raw = rb("temp", "")
        temp = round(int(temp_raw) / 10, 1) if temp_raw.isdigit() else None

        # Conservation mode (Legion specific)
        conservation = self._get_conservation_mode()
        rapid_charge = self._get_rapid_charge()

        return {
            "available": True,
            "capacity": int(capacity) if capacity.isdigit() else 0,
            "status": status,
            "health": health,
            "voltage": voltage,
            "power_now": power_now,
            "cycles": cycles,
            "temp": temp,
            "conservation": conservation,
            "rapid_charge": rapid_charge,
        }

    def _get_conservation_mode(self) -> bool:
        paths = [
            f"{IDEAPAD_SYS_BASEPATH}/conservation_mode",
            f"{LEGION_SYS_BASEPATH}/conservation_mode",
        ]
        for path in paths:
            if Path(path).exists():
                return _read_sysfs(path) == "1"
        return False

    def set_conservation_mode(self, enabled: bool) -> bool:
        paths = [
            f"{IDEAPAD_SYS_BASEPATH}/conservation_mode",
            f"{LEGION_SYS_BASEPATH}/conservation_mode",
        ]
        for path in paths:
            if Path(path).exists():
                return _write_sysfs(path, "1" if enabled else "0")
        return False

    def _get_rapid_charge(self) -> bool:
        path = f"{IDEAPAD_SYS_BASEPATH}/rapid_charge"
        if Path(path).exists():
            return _read_sysfs(path) == "1"
        return False

    def set_rapid_charge(self, enabled: bool) -> bool:
        path = f"{IDEAPAD_SYS_BASEPATH}/rapid_charge"
        if Path(path).exists():
            return _write_sysfs(path, "1" if enabled else "0")
        return False

    # ── Fan control ───────────────────────────────────────────────────

    def _find_legion_hwmon(self) -> Optional[str]:
        try:
            for hwmon in glob.glob(f"{HWMON_PATH}/hwmon*"):
                name_file = os.path.join(hwmon, "name")
                if os.path.exists(name_file):
                    name = Path(name_file).read_text().strip()
                    if "legion" in name.lower():
                        return hwmon
        except Exception:
            pass
        return None

    def get_fan_info(self) -> dict:
        fans = {}
        # Try legion hwmon
        if self._hwmon_path:
            for i in range(1, 5):
                fan_file = f"{self._hwmon_path}/fan{i}_input"
                if Path(fan_file).exists():
                    rpm = int(_read_sysfs(fan_file, "0"))
                    label_file = f"{self._hwmon_path}/fan{i}_label"
                    label = _read_sysfs(label_file, f"Fan {i}") if Path(label_file).exists() else f"Fan {i}"
                    fans[label] = rpm

        # Try any hwmon fan
        if not fans:
            for hwmon in glob.glob(f"{HWMON_PATH}/hwmon*"):
                for i in range(1, 5):
                    fan_file = f"{hwmon}/fan{i}_input"
                    if Path(fan_file).exists():
                        rpm = int(_read_sysfs(fan_file, "0"))
                        if rpm > 0:
                            fans[f"Fan {i}"] = rpm

        # Auto mode
        auto_path = f"{LEGION_SYS_BASEPATH}/fan_mode"
        auto_mode = _read_sysfs(auto_path, "0") if Path(auto_path).exists() else "0"

        # Full speed
        full_speed_path = f"{LEGION_SYS_BASEPATH}/fan_full_speed"
        full_speed = _read_sysfs(full_speed_path, "0") == "1" if Path(full_speed_path).exists() else False

        return {
            "fans": fans,
            "auto_mode": auto_mode in ("1", "auto"),
            "full_speed": full_speed,
        }

    def set_fan_full_speed(self, enabled: bool) -> bool:
        path = f"{LEGION_SYS_BASEPATH}/fan_full_speed"
        if Path(path).exists():
            return _write_sysfs(path, "1" if enabled else "0")
        return False

    # ── CPU / GPU stats ───────────────────────────────────────────────

    def get_cpu_info(self) -> dict:
        freq_mhz = 0
        temp_c = None

        # CPU frequency
        try:
            freq_raw = _read_sysfs("/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq", "0")
            freq_mhz = round(int(freq_raw) / 1000)
        except Exception:
            pass

        # CPU temperature via hwmon
        for hwmon in glob.glob(f"{HWMON_PATH}/hwmon*"):
            name_file = f"{hwmon}/name"
            if Path(name_file).exists():
                name = _read_sysfs(name_file)
                if name in ("coretemp", "k10temp", "zenpower", "acpitz"):
                    temp_file = f"{hwmon}/temp1_input"
                    if Path(temp_file).exists():
                        temp_raw = _read_sysfs(temp_file, "0")
                        temp_c = round(int(temp_raw) / 1000, 1)
                        break

        # CPU usage via /proc/stat
        usage = self._get_cpu_usage()

        return {
            "freq_mhz": freq_mhz,
            "temp_c": temp_c,
            "usage_percent": usage,
        }

    def _get_cpu_usage(self) -> float:
        try:
            with open("/proc/stat") as f:
                line = f.readline()
            parts = line.split()
            total = sum(int(x) for x in parts[1:])
            idle = int(parts[4])
            # simple single-sample — not deltas, returns ~idle ratio
            if total == 0:
                return 0.0
            return round((1 - idle / total) * 100, 1)
        except Exception:
            return 0.0

    def get_gpu_info(self) -> dict:
        # Try nvidia-smi
        ok, out = _run_command(["nvidia-smi", "--query-gpu=temperature.gpu,utilization.gpu,clocks.current.graphics",
                                "--format=csv,noheader,nounits"])
        if ok and out:
            parts = out.strip().split(",")
            if len(parts) >= 3:
                try:
                    return {
                        "temp_c": float(parts[0].strip()),
                        "usage_percent": float(parts[1].strip()),
                        "freq_mhz": int(parts[2].strip()),
                        "vendor": "nvidia",
                    }
                except Exception:
                    pass

        # Try AMD via hwmon
        for hwmon in glob.glob(f"{HWMON_PATH}/hwmon*"):
            name_file = f"{hwmon}/name"
            if Path(name_file).exists():
                name = _read_sysfs(name_file)
                if name == "amdgpu":
                    temp_file = f"{hwmon}/temp1_input"
                    temp = round(int(_read_sysfs(temp_file, "0")) / 1000, 1) if Path(temp_file).exists() else None
                    return {"temp_c": temp, "usage_percent": None, "freq_mhz": None, "vendor": "amd"}

        return {"temp_c": None, "usage_percent": None, "freq_mhz": None, "vendor": "unknown"}

    # ── Display ───────────────────────────────────────────────────────

    def get_brightness(self) -> tuple[int, int]:
        """Returns (current, max) brightness."""
        try:
            for bl in glob.glob(f"{BACKLIGHT_PATH}/*"):
                cur = int(_read_sysfs(f"{bl}/brightness", "0"))
                mx = int(_read_sysfs(f"{bl}/max_brightness", "100"))
                return cur, mx
        except Exception:
            pass
        return 100, 100

    def set_brightness(self, value: int) -> bool:
        try:
            for bl in glob.glob(f"{BACKLIGHT_PATH}/*"):
                return _write_sysfs(f"{bl}/brightness", str(value))
        except Exception:
            pass
        return False

    def get_display_overdrive(self) -> bool:
        path = f"{LEGION_SYS_BASEPATH}/overdrive"
        if Path(path).exists():
            return _read_sysfs(path) == "1"
        return False

    def set_display_overdrive(self, enabled: bool) -> bool:
        path = f"{LEGION_SYS_BASEPATH}/overdrive"
        if Path(path).exists():
            return _write_sysfs(path, "1" if enabled else "0")
        return False

    def get_gsync(self) -> bool:
        path = f"{LEGION_SYS_BASEPATH}/gsync_switch"
        if Path(path).exists():
            return _read_sysfs(path) == "1"
        return False

    def set_gsync(self, enabled: bool) -> bool:
        path = f"{LEGION_SYS_BASEPATH}/gsync_switch"
        if Path(path).exists():
            return _write_sysfs(path, "1" if enabled else "0")
        return False

    # ── Keyboard / RGB ────────────────────────────────────────────────

    def get_fn_lock(self) -> bool:
        path = f"{LEGION_SYS_BASEPATH}/fn_lock"
        if Path(path).exists():
            return _read_sysfs(path) == "1"
        # ideapad
        path2 = f"{IDEAPAD_SYS_BASEPATH}/fn_lock"
        if Path(path2).exists():
            return _read_sysfs(path2) == "1"
        return False

    def set_fn_lock(self, enabled: bool) -> bool:
        for path in [f"{LEGION_SYS_BASEPATH}/fn_lock", f"{IDEAPAD_SYS_BASEPATH}/fn_lock"]:
            if Path(path).exists():
                return _write_sysfs(path, "1" if enabled else "0")
        return False

    def get_super_key_lock(self) -> bool:
        path = f"{LEGION_SYS_BASEPATH}/super_key_lock"
        if Path(path).exists():
            return _read_sysfs(path) == "1"
        return False

    def set_super_key_lock(self, enabled: bool) -> bool:
        path = f"{LEGION_SYS_BASEPATH}/super_key_lock"
        if Path(path).exists():
            return _write_sysfs(path, "1" if enabled else "0")
        return False

    def get_touchpad(self) -> bool:
        path = f"{IDEAPAD_SYS_BASEPATH}/touchpad"
        if Path(path).exists():
            return _read_sysfs(path) == "1"
        return True

    def set_touchpad(self, enabled: bool) -> bool:
        path = f"{IDEAPAD_SYS_BASEPATH}/touchpad"
        if Path(path).exists():
            return _write_sysfs(path, "1" if enabled else "0")
        return False

    def get_camera(self) -> bool:
        path = f"{IDEAPAD_SYS_BASEPATH}/camera_power"
        if Path(path).exists():
            return _read_sysfs(path) == "1"
        return True

    def set_camera(self, enabled: bool) -> bool:
        path = f"{IDEAPAD_SYS_BASEPATH}/camera_power"
        if Path(path).exists():
            return _write_sysfs(path, "1" if enabled else "0")
        return False

    # ── Keyboard backlight brightness ─────────────────────────────────

    def get_kbd_backlight(self) -> int:
        """Returns keyboard backlight level (0-2)."""
        path = f"{LEGION_SYS_BASEPATH}/kbd_backlight"
        if Path(path).exists():
            try:
                return int(_read_sysfs(path, "1"))
            except Exception:
                pass
        return 1

    def set_kbd_backlight(self, level: int) -> bool:
        path = f"{LEGION_SYS_BASEPATH}/kbd_backlight"
        if Path(path).exists():
            return _write_sysfs(path, str(level))
        return False

    # ── RGB via LegionAura ────────────────────────────────────────────

    def set_rgb_zone(self, zone: int, r: int, g: int, b: int, effect: str = "static") -> bool:
        ok, _ = _run_command(["legion_aura", "--zone", str(zone),
                               "--effect", effect,
                               "--color", f"{r:02x}{g:02x}{b:02x}"])
        return ok

    def get_gpu_mode(self) -> str:
        """Get current GPU mode via envycontrol."""
        ok, out = _run_command(["envycontrol", "--query"])
        if ok:
            return out.strip().lower()
        return "hybrid"

    def set_gpu_mode(self, mode: str) -> bool:
        """Set GPU mode via envycontrol (requires reboot)."""
        ok, _ = _pkexec(["envycontrol", "--switch", mode])
        return ok

    # ── Overclocking ──────────────────────────────────────────────────

    def get_pl1(self) -> int:
        """Get PL1 (long-duration power limit) in watts."""
        try:
            for path in glob.glob("/sys/class/powercap/intel-rapl:0/constraint_*_power_limit_uw"):
                if "long" in _read_sysfs(path.replace("power_limit_uw", "name"), ""):
                    return round(int(_read_sysfs(path, "0")) / 1_000_000)
            # fallback
            path = "/sys/class/powercap/intel-rapl:0/constraint_0_power_limit_uw"
            return round(int(_read_sysfs(path, "0")) / 1_000_000)
        except Exception:
            return 45

    def get_pl2(self) -> int:
        """Get PL2 (short-duration power limit) in watts."""
        try:
            path = "/sys/class/powercap/intel-rapl:0/constraint_1_power_limit_uw"
            return round(int(_read_sysfs(path, "0")) / 1_000_000)
        except Exception:
            return 80

    def set_pl1(self, watts: int) -> bool:
        path = "/sys/class/powercap/intel-rapl:0/constraint_0_power_limit_uw"
        if Path(path).exists():
            return _write_sysfs(path, str(watts * 1_000_000))
        return False

    def set_pl2(self, watts: int) -> bool:
        path = "/sys/class/powercap/intel-rapl:0/constraint_1_power_limit_uw"
        if Path(path).exists():
            return _write_sysfs(path, str(watts * 1_000_000))
        return False

    def get_cpu_boost(self) -> bool:
        path = "/sys/devices/system/cpu/cpufreq/boost"
        if Path(path).exists():
            return _read_sysfs(path) == "1"
        return False

    def set_cpu_boost(self, enabled: bool) -> bool:
        path = "/sys/devices/system/cpu/cpufreq/boost"
        if Path(path).exists():
            return _write_sysfs(path, "1" if enabled else "0")
        return False
