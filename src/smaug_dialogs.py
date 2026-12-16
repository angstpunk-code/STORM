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

from typing import Optional, Tuple, Any
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QComboBox,
    QSpinBox, QLineEdit, QTextEdit, QCheckBox, QGridLayout,
    QGroupBox, QDialogButtonBox, QPushButton, QLabel, QStackedWidget,
    QWidget
)
from smaug_parser import ExitData, ResetData, MudProg, AreaFile

try:
    from smaug_tables import EXIT_DIRECTIONS as DIRECTIONS_LIST
except ImportError:
    DIRECTIONS_LIST = [
        "north", "east", "south", "west", "up", "down",
        "northeast", "northwest", "southeast", "southwest", "somewhere"
    ]

try:
    from smaug_tables import EXIT_FLAGS
except ImportError:
    EXIT_FLAGS = [
        "isdoor", "closed", "locked", "secret", "swim", "pickproof",
        "fly", "climb", "dig", "eatkey", "nopassdoor", "hidden",
        "passage", "portal", "rclosed", "rlocked", "can_climb",
        "can_enter", "can_leave", "auto", "noflee", "searchable",
        "bashed", "bashproof", "nomob", "window", "can_look", "isbolt", "bolted"
    ]

try:
    from smaug_tables import RESET_COMMANDS
except ImportError:
    RESET_COMMANDS = {
        "M": "Load Mobile into Room",
        "O": "Place Object in Room",
        "G": "Give Object to Last Loaded Mobile",
        "E": "Equip Object onto Last Loaded Mobile",
        "P": "Put Object inside Container",
        "D": "Set Door State (Open/Closed/Locked)",
        "T": "Add Trap to Exit/Object/Room",
    }

WEAR_LOCATIONS = {
    0: "Light",
    1: "Left Finger",
    2: "Right Finger",
    3: "Neck (1)",
    4: "Neck (2)",
    5: "Body",
    6: "Head",
    7: "Legs",
    8: "Feet",
    9: "Hands",
    10: "Arms",
    11: "Shield",
    12: "About Body",
    13: "Waist",
    14: "Left Wrist",
    15: "Right Wrist",
    16: "Wield",
    17: "Hold",
    18: "Dual Wield",
    19: "Ears",
    20: "Eyes",
    21: "Missile Wield",
    22: "Back",
    23: "Face",
    24: "Left Ankle",
    25: "Right Ankle",
}

PULLTYPES = {
    0: "None",
    1: "Current (Water)",
    2: "Wind / Gust",
    3: "Gravity / Fall",
    4: "Vortex / Whirlwind",
    5: "Quicksand / Sink",
}

TRAP_TYPES = {
    1: "Poison Gas",
    2: "Poison Dart",
    3: "Poison Needle",
    4: "Poison Dagger",
    5: "Poison Arrow",
    6: "Blindness Gas",
    7: "Sleeping Gas",
    8: "Flame",
    9: "Explosion",
    10: "Acid Spray",
    11: "Electric Shock",
    12: "Blade",
    13: "Sex Change",
}

TRAP_TRIGGER_FLAGS = [
    ("Move / Enter", 1),
    ("Open", 2),
    ("Close", 4),
    ("Lock", 8),
    ("Unlock", 16),
    ("Pick", 32),
    ("Get / Take", 64),
    ("Put", 128),
    ("Examine / Look", 256),
]


def _normalize_dialog_args(args: tuple, kwargs: dict) -> Tuple[Optional[AreaFile], int, Any, Optional[QWidget]]:
    """Supports both (area, room_vnum, data, parent) and legacy (room_vnum, data, parent)."""
    area = kwargs.get("area", None)
    room_vnum = kwargs.get("room_vnum", 0)
    data = kwargs.get("exit_data", kwargs.get("reset_data", None))
    parent = kwargs.get("parent", None)

    pos = list(args)
    if pos:
        if isinstance(pos[0], AreaFile):
            area = pos[0]
            if len(pos) > 1:
                room_vnum = pos[1]
            if len(pos) > 2:
                data = pos[2]
            if len(pos) > 3:
                parent = pos[3]
        elif isinstance(pos[0], int):
            room_vnum = pos[0]
            if len(pos) > 1:
                data = pos[1]
            if len(pos) > 2:
                parent = pos[2]
    return area, int(room_vnum or 0), data, parent


class ExitEditorDialog(QDialog):
    def __init__(self, *args, **kwargs):
        area, _room_vnum, exit_data, parent = _normalize_dialog_args(args, kwargs)
        super().__init__(parent)
        self.area = area
        self.exit_data = exit_data if isinstance(exit_data, ExitData) else ExitData()

        self.setWindowTitle("Edit Room Exit")
        self.resize(560, 560)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.dir_combo = QComboBox()
        self.dir_combo.setEditable(True)
        self.dir_combo.addItems(DIRECTIONS_LIST)
        self.dir_combo.setCurrentText(self.exit_data.direction)

        # Destination room selector + spinbox
        dest_row = QHBoxLayout()
        self.to_room_spin = QSpinBox()
        self.to_room_spin.setRange(-1, 2000000000)
        self.to_room_spin.setValue(self.exit_data.to_room)

        self.to_room_combo = QComboBox()
        self.to_room_combo.addItem("(Custom / External VNUM)", None)
        if self.area:
            for r in self.area.rooms:
                self.to_room_combo.addItem(f"[{r.vnum}] {r.name}", r.vnum)
        self._sync_combo_to_spin(self.to_room_combo, self.to_room_spin.value())

        self.to_room_combo.currentIndexChanged.connect(
            lambda _i: self._on_combo_picked(self.to_room_combo, self.to_room_spin)
        )
        self.to_room_spin.valueChanged.connect(
            lambda val: self._sync_combo_to_spin(self.to_room_combo, val)
        )
        dest_row.addWidget(self.to_room_spin)
        dest_row.addWidget(self.to_room_combo, stretch=1)

        # Key selector + spinbox
        key_row = QHBoxLayout()
        self.key_spin = QSpinBox()
        self.key_spin.setRange(-1, 2000000000)
        self.key_spin.setValue(self.exit_data.key)

        self.key_combo = QComboBox()
        self.key_combo.addItem("(-1) No Key Required", -1)
        if self.area:
            for o in self.area.objects:
                self.key_combo.addItem(f"[{o.vnum}] {o.short_desc}", o.vnum)
        self._sync_combo_to_spin(self.key_combo, self.key_spin.value())

        self.key_combo.currentIndexChanged.connect(
            lambda _i: self._on_combo_picked(self.key_combo, self.key_spin)
        )
        self.key_spin.valueChanged.connect(
            lambda val: self._sync_combo_to_spin(self.key_combo, val)
        )
        key_row.addWidget(self.key_spin)
        key_row.addWidget(self.key_combo, stretch=1)

        self.keywords_edit = QLineEdit(self.exit_data.keywords)
        self.keywords_edit.setPlaceholderText("e.g. heavy iron door gate")

        form.addRow("Direction:", self.dir_combo)
        form.addRow("Destination Room:", dest_row)
        form.addRow("Key Object VNUM:", key_row)
        form.addRow("Door Keywords:", self.keywords_edit)
        layout.addLayout(form)

        # Exit Physics (Distance, Pull, Pulltype)
        phys_group = QGroupBox("Exit Distance & Environmental Pull")
        phys_form = QFormLayout(phys_group)
        self.dist_spin = QSpinBox()
        self.dist_spin.setRange(0, 100)
        self.dist_spin.setValue(getattr(self.exit_data, "distance", 0))

        self.pull_spin = QSpinBox()
        self.pull_spin.setRange(-1000, 1000)
        self.pull_spin.setValue(getattr(self.exit_data, "pull", 0))

        self.pulltype_combo = QComboBox()
        for pid, pname in PULLTYPES.items():
            self.pulltype_combo.addItem(f"{pid} - {pname}", pid)
        cur_pt = getattr(self.exit_data, "pulltype", 0)
        idx_pt = self.pulltype_combo.findData(cur_pt)
        if idx_pt >= 0:
            self.pulltype_combo.setCurrentIndex(idx_pt)

        phys_form.addRow("Distance (rooms):", self.dist_spin)
        phys_form.addRow("Pull Force:", self.pull_spin)
        phys_form.addRow("Pull Type:", self.pulltype_combo)
        layout.addWidget(phys_group)

        # Exit Flags Grid
        flags_group = QGroupBox("Exit Flags")
        grid = QGridLayout(flags_group)
        self.flag_checks: dict[str, QCheckBox] = {}
        active_flags = set(self.exit_data.flags)
        for i, fl in enumerate(EXIT_FLAGS):
            cb = QCheckBox(fl)
            cb.setChecked(fl in active_flags)
            self.flag_checks[fl] = cb
            grid.addWidget(cb, i // 4, i % 4)
        layout.addWidget(flags_group)

        layout.addWidget(QLabel("Look Description:"))
        self.desc_edit = QTextEdit()
        self.desc_edit.setPlainText(self.exit_data.description)
        self.desc_edit.setMaximumHeight(95)
        layout.addWidget(self.desc_edit)

        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(self._on_accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

    def _on_combo_picked(self, combo: QComboBox, spin: QSpinBox):
        val = combo.currentData()
        if val is not None:
            spin.blockSignals(True)
            spin.setValue(val)
            spin.blockSignals(False)

    def _sync_combo_to_spin(self, combo: QComboBox, val: int):
        idx = combo.findData(val)
        combo.blockSignals(True)
        combo.setCurrentIndex(idx if idx >= 0 else 0)
        combo.blockSignals(False)

    def _on_accept(self):
        self.exit_data.direction = self.dir_combo.currentText().strip() or "north"
        self.exit_data.to_room = self.to_room_spin.value()
        self.exit_data.key = self.key_spin.value()
        self.exit_data.keywords = self.keywords_edit.text().strip()
        self.exit_data.distance = self.dist_spin.value()
        self.exit_data.pull = self.pull_spin.value()
        self.exit_data.pulltype = self.pulltype_combo.currentData() or 0
        self.exit_data.flags = [fl for fl, cb in self.flag_checks.items() if cb.isChecked()]
        self.exit_data.description = self.desc_edit.toPlainText().rstrip()
        self.accept()


class ResetEditorDialog(QDialog):
    def __init__(self, *args, **kwargs):
        area, room_vnum, reset_data, parent = _normalize_dialog_args(args, kwargs)
        super().__init__(parent)
        self.area = area
        self.room_vnum = room_vnum
        self.reset_data = reset_data if isinstance(reset_data, ResetData) else ResetData(
            command="M", extra=0, arg1=0, arg2=1, arg3=room_vnum
        )

        self.setWindowTitle(f"Edit Room Reset [Room {self.room_vnum}]")
        self.resize(540, 360)

        layout = QVBoxLayout(self)
        top_form = QFormLayout()

        self.cmd_combo = QComboBox()
        for cmd_code, cmd_desc in RESET_COMMANDS.items():
            self.cmd_combo.addItem(f"{cmd_code} - {cmd_desc}", cmd_code)

        cur_cmd = (self.reset_data.command or "M").upper()
        idx = self.cmd_combo.findData(cur_cmd)
        if idx >= 0:
            self.cmd_combo.setCurrentIndex(idx)

        self.extra_spin = QSpinBox()
        self.extra_spin.setRange(0, 100)
        self.extra_spin.setValue(self.reset_data.extra)

        top_form.addRow("Reset Command:", self.cmd_combo)
        top_form.addRow("Extra / Nesting Flag:", self.extra_spin)
        layout.addLayout(top_form)

        # Context-specific parameter inputs
        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_m_page())  # 0: M
        self.stack.addWidget(self._build_o_page())  # 1: O
        self.stack.addWidget(self._build_g_page())  # 2: G
        self.stack.addWidget(self._build_e_page())  # 3: E
        self.stack.addWidget(self._build_p_page())  # 4: P
        self.stack.addWidget(self._build_d_page())  # 5: D
        self.stack.addWidget(self._build_t_page())  # 6: T
        layout.addWidget(self.stack)

        self.cmd_combo.currentIndexChanged.connect(self._on_cmd_changed)
        self._on_cmd_changed()

        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(self._on_accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

    def _make_entity_picker(self, kind: str, initial_val: int) -> Tuple[QSpinBox, QComboBox]:
        spin = QSpinBox()
        spin.setRange(0, 2000000000)
        spin.setValue(initial_val)

        combo = QComboBox()
        combo.addItem("(Custom / External VNUM)", None)
        if self.area:
            if kind == "mobile":
                for m in self.area.mobiles:
                    combo.addItem(f"[{m.vnum}] {m.short_desc}", m.vnum)
            elif kind == "object":
                for o in self.area.objects:
                    combo.addItem(f"[{o.vnum}] {o.short_desc}", o.vnum)
            elif kind == "room":
                for r in self.area.rooms:
                    combo.addItem(f"[{r.vnum}] {r.name}", r.vnum)

        idx = combo.findData(initial_val)
        combo.setCurrentIndex(idx if idx >= 0 else 0)

        combo.currentIndexChanged.connect(
            lambda _i, c=combo, s=spin: s.setValue(c.currentData()) if c.currentData() is not None else None
        )
        spin.valueChanged.connect(
            lambda v, c=combo: c.setCurrentIndex(c.findData(v) if c.findData(v) >= 0 else 0)
        )
        return spin, combo

    def _wrap_picker(self, spin: QSpinBox, combo: QComboBox) -> QHBoxLayout:
        row = QHBoxLayout()
        row.addWidget(spin)
        row.addWidget(combo, stretch=1)
        return row

    def _build_m_page(self) -> QWidget:
        w = QWidget()
        f = QFormLayout(w)
        self.m_mob_spin, self.m_mob_cb = self._make_entity_picker("mobile", self.reset_data.arg1)
        self.m_lim_spin = QSpinBox()
        self.m_lim_spin.setRange(1, 999)
        self.m_lim_spin.setValue(max(1, self.reset_data.arg2))
        self.m_room_spin, self.m_room_cb = self._make_entity_picker(
            "room", self.reset_data.arg3 or self.room_vnum
        )
        f.addRow("Mobile VNUM:", self._wrap_picker(self.m_mob_spin, self.m_mob_cb))
        f.addRow("Max World Limit:", self.m_lim_spin)
        f.addRow("Target Room:", self._wrap_picker(self.m_room_spin, self.m_room_cb))
        return w

    def _build_o_page(self) -> QWidget:
        w = QWidget()
        f = QFormLayout(w)
        self.o_obj_spin, self.o_obj_cb = self._make_entity_picker("object", self.reset_data.arg1)
        self.o_lim_spin = QSpinBox()
        self.o_lim_spin.setRange(1, 999)
        self.o_lim_spin.setValue(max(1, self.reset_data.arg2))
        self.o_room_spin, self.o_room_cb = self._make_entity_picker(
            "room", self.reset_data.arg3 or self.room_vnum
        )
        f.addRow("Object VNUM:", self._wrap_picker(self.o_obj_spin, self.o_obj_cb))
        f.addRow("Max World Limit:", self.o_lim_spin)
        f.addRow("Target Room:", self._wrap_picker(self.o_room_spin, self.o_room_cb))
        return w

    def _build_g_page(self) -> QWidget:
        w = QWidget()
        f = QFormLayout(w)
        self.g_obj_spin, self.g_obj_cb = self._make_entity_picker("object", self.reset_data.arg1)
        self.g_lim_spin = QSpinBox()
        self.g_lim_spin.setRange(1, 999)
        self.g_lim_spin.setValue(max(1, self.reset_data.arg2))
        f.addRow("Object to Give:", self._wrap_picker(self.g_obj_spin, self.g_obj_cb))
        f.addRow("Max Limit:", self.g_lim_spin)
        f.addRow(QLabel("Note: Must follow an M reset in this room."))
        return w

    def _build_e_page(self) -> QWidget:
        w = QWidget()
        f = QFormLayout(w)
        self.e_obj_spin, self.e_obj_cb = self._make_entity_picker("object", self.reset_data.arg1)
        self.e_lim_spin = QSpinBox()
        self.e_lim_spin.setRange(1, 999)
        self.e_lim_spin.setValue(max(1, self.reset_data.arg2))
        self.e_wear_cb = QComboBox()
        for wid, wname in WEAR_LOCATIONS.items():
            self.e_wear_cb.addItem(f"{wid} - {wname}", wid)
        idx = self.e_wear_cb.findData(self.reset_data.arg3)
        if idx >= 0:
            self.e_wear_cb.setCurrentIndex(idx)
        f.addRow("Object to Equip:", self._wrap_picker(self.e_obj_spin, self.e_obj_cb))
        f.addRow("Max Limit:", self.e_lim_spin)
        f.addRow("Wear Location:", self.e_wear_cb)
        return w

    def _build_p_page(self) -> QWidget:
        w = QWidget()
        f = QFormLayout(w)
        self.p_obj_spin, self.p_obj_cb = self._make_entity_picker("object", self.reset_data.arg1)
        self.p_lim_spin = QSpinBox()
        self.p_lim_spin.setRange(1, 999)
        self.p_lim_spin.setValue(max(1, self.reset_data.arg2))
        self.p_cont_spin, self.p_cont_cb = self._make_entity_picker("object", self.reset_data.arg3)
        f.addRow("Object to Put Inside:", self._wrap_picker(self.p_obj_spin, self.p_obj_cb))
        f.addRow("Max Limit:", self.p_lim_spin)
        f.addRow("Target Container VNUM:", self._wrap_picker(self.p_cont_spin, self.p_cont_cb))
        return w

    def _build_d_page(self) -> QWidget:
        w = QWidget()
        f = QFormLayout(w)
        self.d_room_spin, self.d_room_cb = self._make_entity_picker(
            "room", self.reset_data.arg1 or self.room_vnum
        )
        self.d_dir_cb = QComboBox()
        for i, dname in enumerate(DIRECTIONS_LIST[:10]):
            self.d_dir_cb.addItem(f"{i} - {dname.capitalize()}", i)
        idx_d = self.d_dir_cb.findData(self.reset_data.arg2)
        if idx_d >= 0:
            self.d_dir_cb.setCurrentIndex(idx_d)

        self.d_state_cb = QComboBox()
        self.d_state_cb.addItem("0 - Open", 0)
        self.d_state_cb.addItem("1 - Closed", 1)
        self.d_state_cb.addItem("2 - Closed & Locked", 2)
        idx_s = self.d_state_cb.findData(self.reset_data.arg3)
        if idx_s >= 0:
            self.d_state_cb.setCurrentIndex(idx_s)

        f.addRow("Room VNUM:", self._wrap_picker(self.d_room_spin, self.d_room_cb))
        f.addRow("Door Direction:", self.d_dir_cb)
        f.addRow("Door State:", self.d_state_cb)
        return w

    def _build_t_page(self) -> QWidget:
        w = QWidget()
        f = QFormLayout(w)
        self.t_type_cb = QComboBox()
        for tid, tname in TRAP_TYPES.items():
            self.t_type_cb.addItem(f"{tid} - {tname}", tid)
        idx_t = self.t_type_cb.findData(self.reset_data.arg1)
        if idx_t >= 0:
            self.t_type_cb.setCurrentIndex(idx_t)

        self.t_charges_spin = QSpinBox()
        self.t_charges_spin.setRange(1, 100)
        self.t_charges_spin.setValue(max(1, self.reset_data.arg2))

        self.t_trig_spin = QSpinBox()
        self.t_trig_spin.setRange(0, 65535)
        self.t_trig_spin.setValue(self.reset_data.arg3)

        f.addRow("Trap Type:", self.t_type_cb)
        f.addRow("Trap Charges:", self.t_charges_spin)
        f.addRow("Trigger Flags Bitmask:", self.t_trig_spin)
        return w

    def _on_cmd_changed(self):
        cmd = self.cmd_combo.currentData()
        mapping = {"M": 0, "O": 1, "G": 2, "E": 3, "P": 4, "D": 5, "T": 6}
        self.stack.setCurrentIndex(mapping.get(cmd, 0))

    def _on_accept(self):
        cmd = self.cmd_combo.currentData() or "M"
        self.reset_data.command = cmd
        self.reset_data.extra = self.extra_spin.value()

        if cmd == "M":
            self.reset_data.arg1 = self.m_mob_spin.value()
            self.reset_data.arg2 = self.m_lim_spin.value()
            self.reset_data.arg3 = self.m_room_spin.value()
        elif cmd == "O":
            self.reset_data.arg1 = self.o_obj_spin.value()
            self.reset_data.arg2 = self.o_lim_spin.value()
            self.reset_data.arg3 = self.o_room_spin.value()
        elif cmd == "G":
            self.reset_data.arg1 = self.g_obj_spin.value()
            self.reset_data.arg2 = self.g_lim_spin.value()
            self.reset_data.arg3 = 0
        elif cmd == "E":
            self.reset_data.arg1 = self.e_obj_spin.value()
            self.reset_data.arg2 = self.e_lim_spin.value()
            self.reset_data.arg3 = self.e_wear_cb.currentData() or 0
        elif cmd == "P":
            self.reset_data.arg1 = self.p_obj_spin.value()
            self.reset_data.arg2 = self.p_lim_spin.value()
            self.reset_data.arg3 = self.p_cont_spin.value()
        elif cmd == "D":
            self.reset_data.arg1 = self.d_room_spin.value()
            self.reset_data.arg2 = self.d_dir_cb.currentData() or 0
            self.reset_data.arg3 = self.d_state_cb.currentData() or 0
        elif cmd == "T":
            self.reset_data.arg1 = self.t_type_cb.currentData() or 1
            self.reset_data.arg2 = self.t_charges_spin.value()
            self.reset_data.arg3 = self.t_trig_spin.value()

        self.accept()


class MudProgEditorDialog(QDialog):
    PROG_TYPES = [
        "act_prog", "speech_prog", "rand_prog", "fight_prog", "death_prog",
        "hitprcnt_prog", "entry_prog", "greet_prog", "all_greet_prog",
        "give_prog", "bribe_prog", "time_prog", "hour_prog",
        "wear_prog", "remove_prog", "sac_prog", "look_prog", "exa_prog",
        "zap_prog", "get_prog", "drop_prog", "damage_prog", "repair_prog",
        "pull_prog", "push_prog", "sleep_prog", "rest_prog", "leave_prog",
        "script_prog", "use_prog"
    ]

    def __init__(self, prog: Optional[MudProg] = None, parent=None):
        super().__init__(parent)
        self.prog = prog if isinstance(prog, MudProg) else MudProg()

        self.setWindowTitle("Edit MudProg Script")
        self.resize(680, 520)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.type_combo = QComboBox()
        self.type_combo.setEditable(True)
        self.type_combo.addItems(self.PROG_TYPES)
        self.type_combo.setCurrentText(self.prog.type)

        self.arg_edit = QLineEdit(self.prog.arglist)
        self.arg_edit.setPlaceholderText("e.g. 100, hello hi~, 50")

        form.addRow("Trigger Type:", self.type_combo)
        form.addRow("Argument List:", self.arg_edit)
        layout.addLayout(form)

        # Quick-insert helper bar
        var_bar = QHBoxLayout()
        var_bar.addWidget(QLabel("Insert Var:"))
        for label, token in [
            ("$n (Actor)", "$n"),
            ("$i (Self)", "$i"),
            ("$o (Object)", "$o"),
            ("$t (Target)", "$t"),
            ("$r (Rand PC)", "$r"),
        ]:
            btn = QPushButton(label)
            btn.clicked.connect(lambda _c=False, tok=token: self.code_edit.insertPlainText(tok))
            var_bar.addWidget(btn)
        var_bar.addStretch()
        layout.addLayout(var_bar)

        tpl_bar = QHBoxLayout()
        tpl_bar.addWidget(QLabel("Templates:"))
        templates = [
            ("if ispc($n)", "if ispc($n)\n  say Greetings, $n!\nendif\n"),
            ("if / else", "if rand(50)\n  say Heads!\nelse\n  say Tails!\nendif\n"),
            ("mptransfer", "mpechoat $n A portal pulls you through!\nmptransfer $n 100\n"),
            ("mpoload", "mpoload 100 1\ngive all $n\n"),
        ]
        for label, snippet in templates:
            btn = QPushButton(label)
            btn.clicked.connect(lambda _c=False, sn=snippet: self.code_edit.insertPlainText(sn))
            tpl_bar.addWidget(btn)

        btn_indent = QPushButton("Auto-Indent")
        btn_indent.clicked.connect(self._auto_indent)
        tpl_bar.addStretch()
        tpl_bar.addWidget(btn_indent)
        layout.addLayout(tpl_bar)

        layout.addWidget(QLabel("MudProg Commands:"))
        self.code_edit = QTextEdit()
        self.code_edit.setPlainText(self.prog.comlist)
        layout.addWidget(self.code_edit)

        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(self._on_accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

    def _auto_indent(self):
        lines = self.code_edit.toPlainText().splitlines()
        out = []
        depth = 0
        for raw in lines:
            s = raw.strip()
            low = s.lower()
            if low.startswith(("endif", "else", "or ")):
                depth = max(0, depth - 1)
            out.append(("  " * depth) + s if s else "")
            if low.startswith(("if ", "else")):
                depth += 1
        self.code_edit.setPlainText("\n".join(out))

    def _on_accept(self):
        self.prog.type = self.type_combo.currentText().strip() or "act_prog"
        self.prog.arglist = self.arg_edit.text().strip()
        self.prog.comlist = self.code_edit.toPlainText().rstrip()
        self.accept()
