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

from PySide6.QtWidgets import (
    QGroupBox, QVBoxLayout, QHBoxLayout, QFormLayout, QListWidget,
    QPushButton, QDialog, QComboBox, QSpinBox, QDialogButtonBox
)
from smaug_tables import AFFECTED_FLAGS

APPLY_TYPES = {
    0: "None (0)",
    1: "Strength (1)",
    2: "Dexterity (2)",
    3: "Intelligence (3)",
    4: "Wisdom (4)",
    5: "Constitution (5)",
    6: "Sex (6)",
    7: "Class (7)",
    8: "Level (8)",
    9: "Age (9)",
    10: "Height (10)",
    11: "Weight (11)",
    12: "Mana (12)",
    13: "Hit Points (13)",
    14: "Movement (14)",
    15: "Gold (15)",
    16: "Experience (16)",
    17: "Armor Class (17)",
    18: "Hitroll (18)",
    19: "Damroll (19)",
    20: "Save vs Poison (20)",
    21: "Save vs Rod (21)",
    22: "Save vs Paralysis (22)",
    23: "Save vs Breath (23)",
    24: "Save vs Spell (24)",
    25: "Charisma (25)",
    26: "Affected By (26)",
    27: "Resistant (27)",
    28: "Immune (28)",
    29: "Susceptible (29)",
    30: "Weapon Spell (30)",
    31: "Luck (31)",
    32: "Backstab (32)",
    33: "Pick Lock (33)",
    34: "Track (34)",
    35: "Steal (35)",
    36: "Sneak (36)",
    37: "Hide (37)",
    38: "Palm (38)",
    39: "Detrap (39)",
    40: "Dodge (40)",
    41: "Peek (41)",
    42: "Scan (42)",
    43: "Gouge (43)",
    44: "Search (44)",
    45: "Mount (45)",
    46: "Disarm (46)",
    47: "Kick (47)",
    48: "Parry (48)",
    49: "Bash (49)",
    50: "Stun (50)",
    51: "Punch (51)",
    52: "Climb (52)",
    53: "Grip (53)",
    54: "Scribe (54)",
    55: "Brew (55)",
    56: "Wear Spell (56)",
    57: "Remove Spell (57)",
    58: "Emotion (58)",
    59: "Mental State (59)",
    60: "Strip SN (60)",
    61: "Remove Affect (61)",
    62: "Dig (62)",
    63: "Full (63)",
    64: "Thirst (64)",
    65: "Drunk (65)",
    66: "Blood (66)",
    67: "Cook (67)",
    68: "Recurring Spell (68)",
    69: "Contagious (69)",
    70: "Odor (70)",
    71: "Room Flag (71)",
    72: "Sector Type (72)",
    73: "Room Light (73)",
    74: "Teleport Vnum (74)",
    75: "Teleport Delay (75)",
}


def parse_affect_line(line: str) -> tuple[int, int, str]:
    parts = line.strip().split()
    loc = int(parts[0]) if len(parts) > 0 and parts[0].lstrip("-").isdigit() else 18
    mod = int(parts[1]) if len(parts) > 1 and parts[1].lstrip("-").isdigit() else 0
    bit = parts[2] if len(parts) > 2 else ""
    return loc, mod, bit


def format_affect_line(loc: int, mod: int, bit: str = "") -> str:
    return f"{loc} {mod} {bit}".strip() if bit else f"{loc} {mod}"


def describe_affect_line(line: str) -> str:
    loc, mod, bit = parse_affect_line(line)
    loc_name = APPLY_TYPES.get(loc, f"Apply #{loc}")
    sign = "+" if mod >= 0 else ""
    extra = f" [{bit}]" if bit else ""
    return f"{loc_name}: {sign}{mod}{extra}"


class AffectEditorDialog(QDialog):
    def __init__(self, raw_line: str = "18 1", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Edit Object Stat Modifier (Affect)")
        self.resize(420, 200)
        loc, mod, bit = parse_affect_line(raw_line)
        self.result_line = raw_line

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.loc_combo = QComboBox()
        for k, label in APPLY_TYPES.items():
            self.loc_combo.addItem(label, k)
        idx = self.loc_combo.findData(loc)
        if idx >= 0:
            self.loc_combo.setCurrentIndex(idx)

        self.mod_spin = QSpinBox()
        self.mod_spin.setRange(-100000, 100000)
        self.mod_spin.setValue(mod)

        self.bit_combo = QComboBox()
        self.bit_combo.setEditable(True)
        self.bit_combo.addItem("")
        self.bit_combo.addItems(AFFECTED_FLAGS)
        self.bit_combo.setCurrentText(bit)

        form.addRow("Stat / Location:", self.loc_combo)
        form.addRow("Modifier Amount:", self.mod_spin)
        form.addRow("Affected Flag (Optional):", self.bit_combo)

        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(self._apply)
        btns.rejected.connect(self.reject)

        layout.addLayout(form)
        layout.addWidget(btns)

    def _apply(self):
        loc = self.loc_combo.currentData()
        mod = self.mod_spin.value()
        bit = self.bit_combo.currentText().strip()
        self.result_line = format_affect_line(loc, mod, bit)
        self.accept()


class ObjectAffectListWidget(QGroupBox):
    def __init__(self, parent=None):
        super().__init__("Stat Modifiers (Affect)", parent)
        layout = QVBoxLayout(self)
        self.list_widget = QListWidget()
        self.list_widget.setMaximumHeight(95)
        self.list_widget.itemDoubleClicked.connect(self._edit)
        self._affects: list[str] = []

        btn_row = QHBoxLayout()
        btn_add = QPushButton("Add Modifier")
        btn_edit = QPushButton("Edit")
        btn_del = QPushButton("Remove")
        btn_add.clicked.connect(self._add)
        btn_edit.clicked.connect(self._edit)
        btn_del.clicked.connect(self._remove)
        btn_row.addWidget(btn_add)
        btn_row.addWidget(btn_edit)
        btn_row.addWidget(btn_del)

        layout.addWidget(self.list_widget)
        layout.addLayout(btn_row)

    def load_affects(self, affects: list[str]):
        self._affects = affects
        self._refresh()

    def _refresh(self):
        self.list_widget.clear()
        for line in self._affects:
            self.list_widget.addItem(describe_affect_line(line))

    def _add(self):
        dlg = AffectEditorDialog("18 1", parent=self)
        if dlg.exec() == QDialog.Accepted:
            self._affects.append(dlg.result_line)
            self._refresh()

    def _edit(self):
        row = self.list_widget.currentRow()
        if 0 <= row < len(self._affects):
            dlg = AffectEditorDialog(self._affects[row], parent=self)
            if dlg.exec() == QDialog.Accepted:
                self._affects[row] = dlg.result_line
                self._refresh()

    def _remove(self):
        row = self.list_widget.currentRow()
        if 0 <= row < len(self._affects):
            self._affects.pop(row)
            self._refresh()
