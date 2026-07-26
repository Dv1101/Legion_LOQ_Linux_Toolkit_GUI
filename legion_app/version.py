"""
Version and author constants for the Legion / LOQ Linux Toolkit.
Single source of truth — imported by legion_toolkit.py and any page that needs it.
"""

APP_ID        = "io.github.dhruvvaria.legion-loq-toolkit"
APP_VERSION   = "1.1.0"
APP_NAME      = "Legion / LOQ Linux Toolkit"
APP_AUTHOR    = "Dhruv Varia"
APP_EMAIL     = "dhruvvaria1101@gmail.com"
APP_WEBSITE   = "https://github.com/dhruvvaria/legion-loq-linux-toolkit"
APP_ISSUE_URL = "https://github.com/dhruvvaria/legion-loq-linux-toolkit/issues"
APP_COPYRIGHT = "© 2025 Dhruv Varia"

# Semantic version tuple for programmatic comparison
VERSION_TUPLE = (1, 1, 0)

# Changelog — newest first
CHANGELOG = [
    ("1.1.0", "2025-07-26", [
        "Added LOQ device detection and logo display",
        "Dynamic branding (Legion/LOQ) throughout the UI",
        "Updated About dialog with author info",
        "Fixed double-parent widget bug on Home page",
        "Fixed Adw.PreferencesGroup button wrapping",
        "Fixed ampersand in GTK Pango markup strings",
        "Buttons inside PreferencesGroup now wrapped in ActionRow",
        "Refresh timer now catches exceptions to prevent crashes",
    ]),
    ("1.0.0", "2025-07-25", [
        "Initial GNOME GTK4 + libadwaita release",
        "Power profiles, battery, fan, display, keyboard RGB, system, overclock pages",
        "Live CPU/GPU/battery statistics with 3-second refresh",
        "Conservation mode, rapid charge, Fn Lock, Super Key, touchpad, camera toggles",
        "Intel RAPL CPU TDP sliders (PL1/PL2)",
        "GPU OC via nvidia-settings integration",
        "GPU mode switching via envycontrol",
    ]),
]
