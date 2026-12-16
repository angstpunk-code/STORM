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

import copy
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTextEdit, QLineEdit,
    QPushButton, QLabel, QComboBox, QCheckBox, QGridLayout, QGroupBox
)

from smaug_parser import AreaFile, RoomData, MobileData, ObjectData
from smaug_color import render_smaug_ansi_html

DIR_ALIASES = {
    "n": "north", "north": "north",
    "e": "east", "east": "east",
    "s": "south", "south": "south",
    "w": "west", "west": "west",
    "u": "up", "up": "up",
    "d": "down", "down": "down",
    "ne": "northeast", "northeast": "northeast",
    "nw": "northwest", "northwest": "northwest",
    "se": "southeast", "southeast": "southeast",
    "sw": "southwest", "southwest": "southwest",
    "somewhere": "somewhere",
}

DIR_ORDER = [
    "north", "east", "south", "west", "up", "down",
    "northeast", "northwest", "southeast", "southwest", "somewhere"
]


def _norm_dir(raw_dir: str) -> str:
    d = str(raw_dir or "").strip().lower()
    if d.startswith("dir") and len(d) > 3:
        d = d[3:]
    return DIR_ALIASES.get(d, d)


def _get_exit_dest(ex) -> int:
    for attr in ("to_room", "vnum", "dest_vnum", "target_vnum", "destination"):
        val = getattr(ex, attr, None)
        if val is not None:
            try:
                return int(val)
            except (ValueError, TypeError):
                pass
    return -1


def _get_exit_key(ex) -> int:
    for attr in ("key", "key_vnum"):
        val = getattr(ex, attr, None)
        if val is not None:
            try:
                return int(val)
            except (ValueError, TypeError):
                pass
    return -1


def _get_exit_flags(ex) -> list[str]:
    flags = getattr(ex, "flags", None)
    if flags is None:
        flags = getattr(ex, "exit_flags", [])
    if isinstance(flags, str):
        return [f.strip().lower() for f in flags.split() if f.strip()]
    if isinstance(flags, (list, tuple, set)):
        return [str(f).strip().lower() for f in flags if str(f).strip()]
    return []


class WalkthroughDialog(QDialog):
    """Interactive MUD playtest simulator rendering rooms, ANSI colors, exits, and resets."""
    roomVisited = Signal(int)

    def __init__(self, area: AreaFile, start_vnum: int | None = None, parent=None):
        super().__init__(parent)
        self.area = area
        self.setWindowTitle(f"Walkthrough Playtest Mode — {area.name}")
        self.resize(860, 640)

        self.rooms_by_vnum: dict[int, RoomData] = {r.vnum: r for r in getattr(area, "rooms", [])}
        self.mobs_by_vnum: dict[int, MobileData] = {m.vnum: m for m in getattr(area, "mobiles", [])}
        self.objs_by_vnum: dict[int, ObjectData] = {o.vnum: o for o in getattr(area, "objects", [])}

        # Simulated world state populated by resets
        self.room_mobs: dict[int, list[dict]] = {}
        self.room_objs: dict[int, list[dict]] = {}
        self.door_states: dict[tuple[int, str], set[str]] = {}
        self.transcript_html: list[str] = []

        if start_vnum in self.rooms_by_vnum:
            self.current_vnum = start_vnum
        elif self.rooms_by_vnum:
            self.current_vnum = sorted(self.rooms_by_vnum.keys())[0]
        else:
            self.current_vnum = -1

        self._build_ui()
        self.reset_world(announce=False)
        if self.current_vnum != -1:
            self._enter_room(self.current_vnum, emit_sync=True)
        else:
            self._append_mud_text("&RThis area has no rooms to walk through yet.&d\n")

    def _build_ui(self):
        layout = QVBoxLayout(self)

        # Top control bar
        top_bar = QHBoxLayout()
        top_bar.addWidget(QLabel("Jump to Room:"))
        self.room_combo = QComboBox()
        for vnum in sorted(self.rooms_by_vnum.keys()):
            r = self.rooms_by_vnum[vnum]
            self.room_combo.addItem(f"[{vnum}] {r.name}", vnum)
        self.room_combo.currentIndexChanged.connect(self._on_combo_jump)
        top_bar.addWidget(self.room_combo, stretch=1)

        self.sync_map_cb = QCheckBox("Sync 2D World Map")
        self.sync_map_cb.setChecked(True)
        top_bar.addWidget(self.sync_map_cb)

        reset_btn = QPushButton("Reset Area")
        reset_btn.clicked.connect(lambda: self.reset_world(announce=True))
        top_bar.addWidget(reset_btn)

        clear_btn = QPushButton("Clear Screen")
        clear_btn.clicked.connect(self._clear_screen)
        top_bar.addWidget(clear_btn)
        layout.addLayout(top_bar)

        # Terminal output
        self.terminal = QTextEdit()
        self.terminal.setReadOnly(True)
        self.terminal.setStyleSheet(
            "background-color: #0d0d0d; color: #cccccc; border: 1px solid #333; "
            "font-family: Consolas, 'Courier New', monospace; font-size: 10.5pt;"
        )
        layout.addWidget(self.terminal, stretch=1)

        # Bottom controls: command input + directional compass
        bottom_row = QHBoxLayout()

        cmd_col = QVBoxLayout()
        input_row = QHBoxLayout()
        self.cmd_input = QLineEdit()
        self.cmd_input.setPlaceholderText("Enter command: n, e, s, w, u, d, look, look <target>, examine <container>, open <dir>, close <dir>, help...")
        self.cmd_input.returnPressed.connect(self._on_submit_input)
        input_row.addWidget(self.cmd_input, stretch=1)

        send_btn = QPushButton("Send")
        send_btn.clicked.connect(self._on_submit_input)
        input_row.addWidget(send_btn)
        cmd_col.addLayout(input_row)

        quick_row = QHBoxLayout()
        for label, cmd in [
            ("Look", "look"),
            ("Exits", "exits"),
            ("Help", "help"),
        ]:
            b = QPushButton(label)
            b.clicked.connect(lambda _c=False, c=cmd: self._run_ui_command(c))
            quick_row.addWidget(b)
        quick_row.addStretch()
        cmd_col.addLayout(quick_row)
        bottom_row.addLayout(cmd_col, stretch=1)

        # Compass grid
        compass_box = QGroupBox("Movement")
        grid = QGridLayout(compass_box)
        grid.setSpacing(3)
        compass_buttons = [
            ("NW", "northwest", 0, 0),
            ("N", "north", 0, 1),
            ("NE", "northeast", 0, 2),
            ("Up", "up", 0, 3),
            ("W", "west", 1, 0),
            ("Look", "look", 1, 1),
            ("E", "east", 1, 2),
            ("Down", "down", 1, 3),
            ("SW", "southwest", 2, 0),
            ("S", "south", 2, 1),
            ("SE", "southeast", 2, 2),
        ]
        for label, cmd, r, c in compass_buttons:
            btn = QPushButton(label)
            btn.setFixedWidth(44)
            btn.clicked.connect(lambda _checked=False, command=cmd: self._run_ui_command(command))
            grid.addWidget(btn, r, c)
        bottom_row.addWidget(compass_box)

        layout.addLayout(bottom_row)
        self.cmd_input.setFocus()

    def _clear_screen(self):
        self.transcript_html.clear()
        self.terminal.clear()

    def _append_mud_text(self, mud_text: str):
        block_html = render_smaug_ansi_html(mud_text)
        # Strip outer wrapper padding so consecutive lines stack cleanly
        inner = block_html.replace("padding:8px;", "padding:1px 8px;")
        self.transcript_html.append(inner)
        self.terminal.setHtml("".join(self.transcript_html))
        sb = self.terminal.verticalScrollBar()
        sb.setValue(sb.maximum())

    def _on_combo_jump(self, idx: int):
        vnum = self.room_combo.itemData(idx)
        if isinstance(vnum, int) and vnum in self.rooms_by_vnum and vnum != self.current_vnum:
            self._append_mud_text(f"&Y> goto {vnum}&d")
            self._enter_room(vnum, emit_sync=True)

    def _on_submit_input(self):
        raw = self.cmd_input.text().strip()
        self.cmd_input.clear()
        if not raw:
            self.execute_command("look")
            return
        self._append_mud_text(f"&z> {raw}&d")
        self.execute_command(raw)

    def _run_ui_command(self, cmd: str):
        self._append_mud_text(f"&z> {cmd}&d")
        self.execute_command(cmd)
        self.cmd_input.setFocus()

    def reset_world(self, announce: bool = True):
        """Simulates SmaugFUSS area reset execution across all rooms."""
        self.room_mobs = {v: [] for v in self.rooms_by_vnum}
        self.room_objs = {v: [] for v in self.rooms_by_vnum}
        self.door_states = {}

        # Initialize default exit door flags
        for vnum, room in self.rooms_by_vnum.items():
            for ex in getattr(room, "exits", []):
                d = _norm_dir(getattr(ex, "direction", ""))
                flags = set(_get_exit_flags(ex))
                self.door_states[(vnum, d)] = flags

        # Gather all resets (either per-room or area-wide)
        all_resets = []
        for vnum in sorted(self.rooms_by_vnum.keys()):
            room = self.rooms_by_vnum[vnum]
            for rst in getattr(room, "resets", []):
                all_resets.append((vnum, rst))
        for rst in getattr(self.area, "resets", []):
            all_resets.append((None, rst))

        last_mob: dict | None = None
        last_obj: dict | None = None
        obj_instances: dict[int, list[dict]] = {}

        for owner_room_vnum, rst in all_resets:
            cmd = str(getattr(rst, "command", "") or "").strip().upper()
            arg1 = int(getattr(rst, "arg1", 0) or 0)
            arg2 = int(getattr(rst, "arg2", 0) or 0)
            arg3 = int(getattr(rst, "arg3", 0) or 0)
            arg4 = int(getattr(rst, "arg4", 0) or 0)

            if cmd == "M":
                room_vnum = arg3 if arg3 in self.rooms_by_vnum else (owner_room_vnum or -1)
                if room_vnum in self.room_mobs:
                    mob_proto = self.mobs_by_vnum.get(arg1)
                    inst = {
                        "vnum": arg1,
                        "proto": mob_proto,
                        "name": mob_proto.short_desc if mob_proto else f"mobile #{arg1}",
                        "long_desc": (mob_proto.long_desc.strip() if mob_proto and mob_proto.long_desc.strip()
                                      else f"{mob_proto.short_desc if mob_proto else f'Mobile #{arg1}'} is standing here."),
                        "keywords": mob_proto.keywords if mob_proto else str(arg1),
                        "equipped": [],
                        "inventory": [],
                    }
                    self.room_mobs[room_vnum].append(inst)
                    last_mob = inst

            elif cmd == "O":
                room_vnum = arg3 if arg3 in self.rooms_by_vnum else (owner_room_vnum or -1)
                if room_vnum in self.room_objs:
                    obj_proto = self.objs_by_vnum.get(arg1)
                    inst = {
                        "vnum": arg1,
                        "proto": obj_proto,
                        "name": obj_proto.short_desc if obj_proto else f"object #{arg1}",
                        "long_desc": (obj_proto.long_desc.strip() if obj_proto and obj_proto.long_desc.strip()
                                      else f"{obj_proto.short_desc if obj_proto else f'Object #{arg1}'} lies here."),
                        "keywords": obj_proto.keywords if obj_proto else str(arg1),
                        "contents": [],
                    }
                    self.room_objs[room_vnum].append(inst)
                    obj_instances.setdefault(arg1, []).append(inst)
                    last_obj = inst

            elif cmd == "G" and last_mob is not None:
                obj_proto = self.objs_by_vnum.get(arg1)
                inst = {
                    "vnum": arg1,
                    "proto": obj_proto,
                    "name": obj_proto.short_desc if obj_proto else f"object #{arg1}",
                    "keywords": obj_proto.keywords if obj_proto else str(arg1),
                    "contents": [],
                }
                last_mob["inventory"].append(inst)
                obj_instances.setdefault(arg1, []).append(inst)
                last_obj = inst

            elif cmd == "E" and last_mob is not None:
                obj_proto = self.objs_by_vnum.get(arg1)
                inst = {
                    "vnum": arg1,
                    "proto": obj_proto,
                    "name": obj_proto.short_desc if obj_proto else f"object #{arg1}",
                    "keywords": obj_proto.keywords if obj_proto else str(arg1),
                    "wear_loc": arg3,
                    "contents": [],
                }
                last_mob["equipped"].append(inst)
                obj_instances.setdefault(arg1, []).append(inst)
                last_obj = inst

            elif cmd == "P":
                obj_proto = self.objs_by_vnum.get(arg1)
                inst = {
                    "vnum": arg1,
                    "proto": obj_proto,
                    "name": obj_proto.short_desc if obj_proto else f"object #{arg1}",
                    "keywords": obj_proto.keywords if obj_proto else str(arg1),
                    "contents": [],
                }
                containers = obj_instances.get(arg3, [])
                target_container = containers[-1] if containers else last_obj
                if target_container is not None:
                    target_container["contents"].append(inst)
                obj_instances.setdefault(arg1, []).append(inst)

            elif cmd == "D":
                room_vnum = arg1 if arg1 in self.rooms_by_vnum else (owner_room_vnum or -1)
                dir_idx_map = {
                    0: "north", 1: "east", 2: "south", 3: "west", 4: "up", 5: "down",
                    6: "northeast", 7: "northwest", 8: "southeast", 9: "southwest", 10: "somewhere"
                }
                d_name = dir_idx_map.get(arg2, "")
                if (room_vnum, d_name) in self.door_states:
                    st = self.door_states[(room_vnum, d_name)]
                    st.discard("closed")
                    st.discard("locked")
                    if arg3 == 1:
                        st.add("closed")
                    elif arg3 == 2:
                        st.add("closed")
                        st.add("locked")

        if announce:
            self._append_mud_text("&G[Area resets executed — mobiles, objects, containers, and doors restored.]&d")
            if self.current_vnum != -1:
                self._render_room(self.current_vnum)

    def _enter_room(self, vnum: int, emit_sync: bool = True):
        self.current_vnum = vnum
        idx = self.room_combo.findData(vnum)
        if idx >= 0 and self.room_combo.currentIndex() != idx:
            self.room_combo.blockSignals(True)
            self.room_combo.setCurrentIndex(idx)
            self.room_combo.blockSignals(False)

        self._render_room(vnum)
        if emit_sync and self.sync_map_cb.isChecked():
            self.roomVisited.emit(vnum)

    def _render_room(self, vnum: int):
        room = self.rooms_by_vnum.get(vnum)
        if not room:
            self._append_mud_text(f"&RRoom VNUM {vnum} does not exist in this area.&d")
            return

        sector = getattr(room, "sector", "inside")
        lines = []
        # 1. Room Title
        lines.append(f"&C{room.name}&d &z[VNUM {room.vnum} | {sector}]&d")

        # 2. Room Description
        desc = (room.description or "").rstrip()
        if desc:
            lines.append(f"&w{desc}&d")

        # 3. Exits (placed directly after description)
        exits = getattr(room, "exits", [])
        exit_tokens = []
        exits_by_dir = {}
        for ex in exits:
            d = _norm_dir(getattr(ex, "direction", ""))
            if d:
                exits_by_dir[d] = ex
        for d in DIR_ORDER:
            if d in exits_by_dir:
                st = self.door_states.get((vnum, d), set())
                if "closed" in st or "locked" in st:
                    exit_tokens.append(f"[{d}]")
                else:
                    exit_tokens.append(d)
        for d in exits_by_dir:
            if d not in DIR_ORDER:
                exit_tokens.append(d)

        exits_str = " ".join(exit_tokens) if exit_tokens else "none"
        lines.append(f"&cExits: {exits_str}&d")

        # 4. Ground Objects
        for obj in self.room_objs.get(vnum, []):
            lines.append(f"&g{obj['long_desc']}&d")

        # 5. Spawned Mobiles
        for mob in self.room_mobs.get(vnum, []):
            lines.append(f"&Y{mob['long_desc']}&d")

        self._append_mud_text("\n".join(lines))

    def execute_command(self, raw: str):
        parts = raw.strip().split(None, 1)
        if not parts:
            self._render_room(self.current_vnum)
            return

        verb = parts[0].lower()
        arg = parts[1].strip() if len(parts) > 1 else ""

        if verb in DIR_ALIASES:
            self._try_move(DIR_ALIASES[verb])
        elif verb in ("l", "look"):
            if not arg:
                self._render_room(self.current_vnum)
            else:
                self._look_target(arg)
        elif verb in ("exa", "examine"):
            if not arg:
                self._append_mud_text("Examine what?")
            else:
                self._look_target(arg, examine=True)
        elif verb == "exits":
            self._show_detailed_exits()
        elif verb == "open":
            self._toggle_door(arg, opening=True)
        elif verb == "close":
            self._toggle_door(arg, opening=False)
        elif verb == "reset":
            self.reset_world(announce=True)
        elif verb in ("help", "?"):
            self._append_mud_text(
                "&WWalkthrough Commands:&d\n"
                "  &Cn, e, s, w, u, d, ne, nw, se, sw&d — Move in a direction\n"
                "  &Clook (l)&d — View current room, exits, objects, and mobs\n"
                "  &Clook <keyword>&d — Inspect a room extra description, object, or mob's gear\n"
                "  &Cexamine <container>&d — Inspect a container and list items inside it\n"
                "  &Copen / close <dir or door>&d — Open or close a door exit\n"
                "  &Cexits&d — Show detailed exit destinations and door flags\n"
                "  &Creset&d — Re-run all area resets"
            )
        else:
            self._append_mud_text(f"Huh? Unknown command '{verb}'. Type &Chelp&d for available commands.")

    def _find_exit_in_room(self, vnum: int, direction: str):
        room = self.rooms_by_vnum.get(vnum)
        if not room:
            return None
        target_d = _norm_dir(direction)
        for ex in getattr(room, "exits", []):
            if _norm_dir(getattr(ex, "direction", "")) == target_d:
                return ex
        return None

    def _try_move(self, direction: str):
        ex = self._find_exit_in_room(self.current_vnum, direction)
        if ex is None:
            self._append_mud_text("Alas, you cannot go that way.")
            return

        st = self.door_states.get((self.current_vnum, direction), set())
        if "closed" in st or "locked" in st:
            kw = getattr(ex, "keywords", "") or ""
            door_name = kw.split()[0] if kw.strip() else "door"
            self._append_mud_text(f"The {door_name} is closed.")
            return

        dest_vnum = _get_exit_dest(ex)
        if dest_vnum not in self.rooms_by_vnum:
            self._append_mud_text(f"&YThat exit leads outside this area (to VNUM {dest_vnum}).&d")
            return

        self._enter_room(dest_vnum, emit_sync=True)

    def _toggle_door(self, target: str, opening: bool):
        if not target:
            self._append_mud_text("Open what?" if opening else "Close what?")
            return
        room = self.rooms_by_vnum.get(self.current_vnum)
        if not room:
            return

        t_low = target.lower()
        matched_dir = DIR_ALIASES.get(t_low)
        matched_ex = None

        for ex in getattr(room, "exits", []):
            d = _norm_dir(getattr(ex, "direction", ""))
            kws = [k.lower() for k in (getattr(ex, "keywords", "") or "").split()]
            if matched_dir == d or t_low in kws or (t_low == "door" and "isdoor" in _get_exit_flags(ex)):
                matched_dir = d
                matched_ex = ex
                break

        if not matched_ex or not matched_dir:
            self._append_mud_text(f"You see no '{target}' here.")
            return

        st = self.door_states.setdefault((self.current_vnum, matched_dir), set())
        kw = getattr(matched_ex, "keywords", "") or ""
        door_name = kw.split()[0] if kw.strip() else "door"

        if opening:
            if "closed" not in st and "locked" not in st:
                self._append_mud_text(f"The {door_name} is already open.")
                return
            st.discard("closed")
            st.discard("locked")
            self._append_mud_text(f"You open the {door_name}.")
        else:
            if "closed" in st:
                self._append_mud_text(f"The {door_name} is already closed.")
                return
            st.add("closed")
            self._append_mud_text(f"You close the {door_name}.")

    def _show_detailed_exits(self):
        room = self.rooms_by_vnum.get(self.current_vnum)
        if not room:
            return
        exits = getattr(room, "exits", [])
        if not exits:
            self._append_mud_text("&cObvious exits: None.&d")
            return
        lines = ["&cObvious exits:&d"]
        for ex in exits:
            d = _norm_dir(getattr(ex, "direction", ""))
            dest = _get_exit_dest(ex)
            dest_room = self.rooms_by_vnum.get(dest)
            dest_label = f"{dest_room.name} (VNUM {dest})" if dest_room else f"External / VNUM {dest}"
            st = sorted(self.door_states.get((self.current_vnum, d), set()))
            flag_str = f" [{', '.join(st)}]" if st else ""
            lines.append(f"  &W{d:<10}&d -> {dest_label}{flag_str}")
        self._append_mud_text("\n".join(lines))

    def _look_target(self, target: str, examine: bool = False):
        room = self.rooms_by_vnum.get(self.current_vnum)
        if not room:
            return
        t_low = target.lower()

        # 1. Room Extra Descriptions
        for ed in getattr(room, "extra_descs", []):
            kws = [k.lower() for k in (getattr(ed, "keywords", "") or "").split()]
            if t_low in kws or any(k.startswith(t_low) for k in kws):
                self._append_mud_text(f"&w{(ed.description or '').rstrip()}&d")
                return

        # 2. Ground Objects
        for obj in self.room_objs.get(self.current_vnum, []):
            kws = [k.lower() for k in (obj.get("keywords") or "").split()]
            if t_low in kws or any(k.startswith(t_low) for k in kws):
                proto = obj.get("proto")
                lines = [f"&g{obj['name']}&d &z[VNUM {obj['vnum']}]&d"]
                if proto and getattr(proto, "extra_descs", None):
                    lines.append(f"&w{proto.extra_descs[0].description.rstrip()}&d")
                elif proto and getattr(proto, "long_desc", None):
                    lines.append(f"&w{proto.long_desc.rstrip()}&d")
                if obj.get("contents"):
                    lines.append("&cWhen you look inside, you see:&d")
                    for inner in obj["contents"]:
                        lines.append(f"  &g{inner['name']}&d &z[VNUM {inner['vnum']}]&d")
                elif examine:
                    lines.append("&z(Empty)&d")
                self._append_mud_text("\n".join(lines))
                return

        # 3. Spawned Mobiles
        for mob in self.room_mobs.get(self.current_vnum, []):
            kws = [k.lower() for k in (mob.get("keywords") or "").split()]
            if t_low in kws or any(k.startswith(t_low) for k in kws):
                proto = mob.get("proto")
                lines = [f"&Y{mob['name']}&d &z[VNUM {mob['vnum']}]&d"]
                if proto and getattr(proto, "description", None) and proto.description.strip():
                    lines.append(f"&w{proto.description.rstrip()}&d")
                if mob.get("equipped"):
                    lines.append("&cEquipped gear:&d")
                    for eq in mob["equipped"]:
                        lines.append(f"  &g{eq['name']}&d &z[VNUM {eq['vnum']}]&d")
                if mob.get("inventory"):
                    lines.append("&cCarrying:&d")
                    for inv in mob["inventory"]:
                        lines.append(f"  &g{inv['name']}&d &z[VNUM {inv['vnum']}]&d")
                self._append_mud_text("\n".join(lines))
                return

        self._append_mud_text("You do not see that here.")


AreaWalkthroughDialog = WalkthroughDialog
