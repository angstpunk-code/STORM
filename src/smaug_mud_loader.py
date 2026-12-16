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

import json
import os
from dataclasses import dataclass, field
from smaug_parser import parse_area_file

CONFIG_FILE = "editor_config.json"


@dataclass
class MudContext:
    """Server-wide context loaded from a SmaugFUSS root directory."""
    mud_root: str = ""
    races: list[str] = field(default_factory=list)
    classes: list[str] = field(default_factory=list)
    skills: list[str] = field(default_factory=list)
    external_rooms: dict[int, str] = field(default_factory=dict)
    external_mobiles: dict[int, str] = field(default_factory=dict)
    external_objects: dict[int, str] = field(default_factory=dict)

    @classmethod
    def load_saved(cls) -> "MudContext":
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                root = data.get("mud_root", "")
                if root and os.path.isdir(root):
                    return cls.from_directory(root)
            except Exception:
                pass
        return cls()

    def save_config(self):
        data = {}
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except Exception:
                data = {}
        data["mud_root"] = self.mud_root
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass

    @classmethod
    def from_directory(cls, root_dir: str) -> "MudContext":
        ctx = cls(mud_root=root_dir)
        if not root_dir or not os.path.isdir(root_dir):
            return ctx

        # 1. Load Races (races/race.lst -> *.race)
        races_dir = os.path.join(root_dir, "races")
        race_lst = os.path.join(races_dir, "race.lst")
        if os.path.isfile(race_lst):
            for fname in cls._read_lst(race_lst):
                rpath = os.path.join(races_dir, fname)
                name = cls._extract_tilde_field(rpath, "Name")
                if name:
                    ctx.races.append(name.lower())

        # 2. Load Classes (classes/class.lst -> *.class)
        classes_dir = os.path.join(root_dir, "classes")
        class_lst = os.path.join(classes_dir, "class.lst")
        if os.path.isfile(class_lst):
            for fname in cls._read_lst(class_lst):
                cpath = os.path.join(classes_dir, fname)
                name = cls._extract_tilde_field(cpath, "Name")
                if name:
                    ctx.classes.append(name.lower())

        # 3. Load Skills & Spells (system/skills.dat)
        skills_dat = os.path.join(root_dir, "system", "skills.dat")
        if os.path.isfile(skills_dat):
            try:
                with open(skills_dat, "r", encoding="latin-1", errors="ignore") as f:
                    for line in f:
                        s = line.strip()
                        if s.startswith("Name "):
                            val = s[5:].strip().rstrip("~").strip()
                            if val:
                                ctx.skills.append(val)
            except Exception:
                pass

        # 4. Index External Areas (area/area.lst -> *.are)
        area_dir = os.path.join(root_dir, "area")
        area_lst = os.path.join(area_dir, "area.lst")
        if os.path.isfile(area_lst):
            for fname in cls._read_lst(area_lst):
                apath = os.path.join(area_dir, fname)
                if not os.path.isfile(apath):
                    continue
                try:
                    with open(apath, "r", encoding="latin-1", errors="ignore") as f:
                        area = parse_area_file(f.read())
                    for r in area.rooms:
                        ctx.external_rooms[r.vnum] = f"{r.name} ({fname})"
                    for m in area.mobiles:
                        ctx.external_mobiles[m.vnum] = f"{m.short_desc} ({fname})"
                    for o in area.objects:
                        ctx.external_objects[o.vnum] = f"{o.short_desc} ({fname})"
                except Exception:
                    continue

        ctx.save_config()
        return ctx

    @staticmethod
    def _read_lst(lst_path: str) -> list[str]:
        items = []
        try:
            with open(lst_path, "r", encoding="latin-1", errors="ignore") as f:
                for line in f:
                    s = line.strip()
                    if not s or s.startswith("*") or s.startswith("#"):
                        continue
                    if s == "$":
                        break
                    items.append(s)
        except Exception:
            pass
        return items

    @staticmethod
    def _extract_tilde_field(filepath: str, key: str) -> str:
        if not os.path.isfile(filepath):
            return ""
        try:
            with open(filepath, "r", encoding="latin-1", errors="ignore") as f:
                for line in f:
                    s = line.strip()
                    if s.startswith(key + " ") or s.startswith(key + "\t"):
                        return s[len(key):].strip().rstrip("~").strip()
        except Exception:
            pass
        return ""
