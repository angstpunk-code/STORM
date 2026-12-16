# ==============================================================================
# STORM (Smaug Toolkit for Objects, Rooms, & Mobs)
# Copyright (c) 2026 Eric J. Stegner 
#
# Licensed for non-commercial use only. Original headers must remain intact.
#
# The author would like to hear from you. If you use this project, make 
# modifications, have a bug to report or have suggestions for future updates, 
# send an email to: angstpunk+STORM@gmail.com
# ==============================================================================

import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication
import PyInstaller.__main__

import storm_icon

HIDDEN_IMPORTS = [
    "storm_icon",
    "smaug_parser",
    "smaug_tables",
    "smaug_validator",
    "smaug_helpers",
    "smaug_dialogs",
    "smaug_map",
    "smaug_advanced_widgets",
    "smaug_affects",
    "smaug_combat_widgets",
    "smaug_color",
    "smaug_extra_selectors",
    "smaug_item_values",
    "smaug_mud_loader",
    "smaug_wheel_guard",
    "smaug_reports",
    "smaug_populate",
    "smaug_walkthrough",
]


def ensure_ico(ico_path: Path) -> bool:
    if hasattr(storm_icon, "save_storm_ico"):
        storm_icon.save_storm_ico(str(ico_path))
        return ico_path.exists()

    app = QApplication.instance() or QApplication(sys.argv)
    if hasattr(storm_icon, "create_storm_pixmap"):
        pm = storm_icon.create_storm_pixmap(256)
    elif hasattr(storm_icon, "create_storm_icon"):
        pm = storm_icon.create_storm_icon().pixmap(256, 256)
    else:
        return False

    return pm.save(str(ico_path), "ICO")


def build():
    src_dir = Path(__file__).resolve().parent
    ico_path = src_dir / "storm.ico"

    args = [
        str(src_dir / "main.py"),
        "--name=STORM",
        "--onefile",
        "--windowed",
        "--noconfirm",
        "--clean",
        f"--paths={src_dir}",
    ]

    if ensure_ico(ico_path):
        args.append(f"--icon={ico_path}")

    for mod in HIDDEN_IMPORTS:
        args.append(f"--hidden-import={mod}")

    PyInstaller.__main__.run(args)
    print(f"\nBuild complete! Executable location: {src_dir / 'dist' / 'STORM.exe'}")


if __name__ == "__main__":
    build()
