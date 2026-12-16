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

from shiboken6 import isValid
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QGroupBox, QFormLayout, QSpinBox, QComboBox, QCheckBox,
    QWidget, QHBoxLayout, QVBoxLayout, QLabel
)
from smaug_parser import AreaFile, ObjectData
from smaug_tables import ITEM_VALUE_SCHEMAS, WEAPON_TYPES, LIQUID_TYPES, CONTAINER_FLAGS
from smaug_combat_widgets import SMAUG_SPELLS

WEAPON_SKILLS = {
    0: "None / Barehand",
    1: "Long Blades",
    2: "Short Blades",
    3: "Flexible Arms (Whips)",
    4: "Talonous Arms (Claws)",
    5: "Bludgeons",
    6: "Missile Weapons",
    7: "Polearms",
}

PROJECTILE_TYPES = {
    0: "None",
    13: "Bolt",
    14: "Arrow",
    15: "Dart",
    16: "Stone",
}

COIN_TYPES = {
    0: "Gold",
    1: "Silver",
    2: "Copper",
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

FURNITURE_FLAGS = {
    1: "Stand At",
    2: "Stand On",
    4: "Stand In",
    8: "Sit At",
    16: "Sit On",
    32: "Sit In",
    64: "Rest At",
    128: "Rest On",
    256: "Rest In",
    512: "Sleep At",
    1024: "Sleep On",
    2048: "Sleep In",
    4096: "Put At",
    8192: "Put On",
    16384: "Put In",
    32768: "Put Inside",
}

PORTAL_FLAGS = {
    1: "No Curse",
    2: "Go With",
    4: "Buggy",
    8: "Random",
}

PIPE_FLAGS = {
    1: "Tamped",
    2: "Lit",
    4: "Hot",
    8: "Dirty",
    16: "Filthy",
    32: "Going Out",
    64: "Burnt",
    128: "Full",
}

TRIGGER_FLAGS = {
    1: "Up",
    2: "Unlock",
    4: "Lock",
    8: "Open",
    16: "Close",
    32: "Passage",
    64: "Teleport",
    128: "Teleport All",
    256: "Teleport Plus",
    512: "Death",
    1024: "Cast Spell",
    2048: "Fake Blade",
    4096: "Rand4",
    8192: "Rand6",
    16384: "Trap",
    32768: "Door",
}

SPELL_SLOTS_BY_TYPE = {
    "potion": {1: 0, 2: 1, 3: 2},
    "scroll": {1: 0, 2: 1, 3: 2},
    "pill":   {1: 0, 2: 1, 3: 2},
    "wand":   {3: 0},
    "staff":  {3: 0},
    "salve":  {4: 0, 5: 1},
}


class BitmaskHelperWidget(QWidget):
    """Inline checkbox bar synced with a numeric QSpinBox."""
    def __init__(self, flag_map: dict[int, str], spinbox: QSpinBox, parent=None):
        super().__init__(parent)
        self.flag_map = flag_map
        self.spinbox = spinbox
        self.checks: dict[int, QCheckBox] = {}

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        for bit, label in flag_map.items():
            cb = QCheckBox(label)
            cb.stateChanged.connect(self._on_check_changed)
            self.checks[bit] = cb
            layout.addWidget(cb)
        layout.addStretch()

        self.spinbox.valueChanged.connect(self._on_spin_changed)
        self._on_spin_changed(self.spinbox.value())

    def _on_check_changed(self):
        val = 0
        for bit, cb in self.checks.items():
            if cb.isChecked():
                val |= bit
        self.spinbox.blockSignals(True)
        self.spinbox.setValue(val)
        self.spinbox.blockSignals(False)

    def _on_spin_changed(self, val: int):
        for bit, cb in self.checks.items():
            cb.blockSignals(True)
            cb.setChecked(bool(val & bit))
            cb.blockSignals(False)


class ObjectValuesWidget(QGroupBox):
    """Context-aware v0-v5 editor with human-readable dropdowns, pickers, and bitmasks."""
    def __init__(self, area: AreaFile | None = None, parent=None):
        super().__init__("Item Values (v0 - v5)", parent)
        self.area = area or AreaFile()
        self.current_type = "none"
        self.spell_combos: dict[int, QComboBox] = {}
        self.available_spells = list(SMAUG_SPELLS)

        self.form = QFormLayout(self)
        self.labels: list[QLabel] = []
        self.containers: list[QWidget] = []
        self.spinboxes: list[QSpinBox] = []

        for i in range(6):
            lbl = QLabel(f"v{i}:")
            cont = QWidget()
            hbox = QHBoxLayout(cont)
            hbox.setContentsMargins(0, 0, 0, 0)
            sb = QSpinBox()
            sb.setRange(-2_000_000_000, 2_000_000_000)
            hbox.addWidget(sb)

            self.labels.append(lbl)
            self.containers.append(cont)
            self.spinboxes.append(sb)
            self.form.addRow(lbl, cont)

    def set_available_spells(self, spells: list[str]):
        merged = ["NONE"]
        seen = {"none"}
        for s in list(SMAUG_SPELLS) + list(spells):
            clean = s.strip()
            if clean and clean.lower() not in seen:
                merged.append(clean)
                seen.add(clean.lower())
        self.available_spells = merged

    def load_object(self, area: AreaFile, obj: ObjectData):
        self.area = area
        vals = (list(obj.values) + [0] * 6)[:6]
        for i in range(6):
            self.spinboxes[i].setValue(vals[i])
        self.configure_for_type(area, obj, obj.item_type)

    def configure_for_type(self, area: AreaFile, obj: ObjectData, item_type: str):
        self.area = area
        norm_type = (item_type or "none").strip().lower()
        self.current_type = norm_type
        self.spell_combos.clear()

        schema = ITEM_VALUE_SCHEMAS.get(norm_type, ["Unused"] * 6)
        spell_map = SPELL_SLOTS_BY_TYPE.get(norm_type, {})

        # Normalize obj.spells into a 3-item list
        if isinstance(obj.spells, list):
            spells = (list(obj.spells) + ["NONE"] * 3)[:3]
        elif isinstance(obj.spells, str) and obj.spells.strip():
            spells = (obj.spells.replace("'", "").split() + ["NONE"] * 3)[:3]
        else:
            spells = ["NONE", "NONE", "NONE"]
        obj.spells = spells

        for i in range(6):
            self.labels[i].setText(f"v{i} ({schema[i]}):")
            cont = self.containers[i]
            old_layout = cont.layout()

            # Rebuild slot container cleanly while preserving spinboxes[i]
            sb = self.spinboxes[i]
            sb.setParent(None)
            while old_layout.count():
                item = old_layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()

            # 1. Spell slots on potions, scrolls, pills, wands, staves, salves
            if i in spell_map:
                slot_idx = spell_map[i]
                combo = QComboBox()
                combo.setEditable(True)
                combo.addItems(self.available_spells)
                cur_spell = spells[slot_idx] if slot_idx < len(spells) else "NONE"
                combo.setCurrentText(cur_spell or "NONE")
                combo.currentTextChanged.connect(
                    lambda txt, s_idx=slot_idx, o=obj: self._on_spell_changed(o, s_idx, txt)
                )
                self.spell_combos[slot_idx] = combo
                old_layout.addWidget(combo)
                continue

            old_layout.addWidget(sb)

            # 2. Enumerated dropdown helpers
            enum_dict = None
            if norm_type in ("weapon", "fireweapon", "missile") and i == 3:
                enum_dict = WEAPON_TYPES
            elif norm_type == "weapon" and i == 4:
                enum_dict = WEAPON_SKILLS
            elif norm_type in ("missile", "quiver") and ((norm_type == "missile" and i == 4) or (norm_type == "quiver" and i == 2)):
                enum_dict = PROJECTILE_TYPES
            elif norm_type in ("drinkcon", "fountain", "blood") and i == 2:
                enum_dict = LIQUID_TYPES
            elif norm_type == "money" and i == 1:
                enum_dict = COIN_TYPES
            elif norm_type in ("trap", "oldtrap") and i == 1:
                enum_dict = TRAP_TYPES
            elif norm_type == "light" and i == 2:
                enum_dict = {-1: "Infinite (-1)", 24: "24 Hours", 100: "100 Hours"}

            if enum_dict is not None:
                combo = QComboBox()
                for code, name in enum_dict.items():
                    combo.addItem(f"{code} - {name}", code)
                idx = combo.findData(sb.value())
                if idx >= 0:
                    combo.setCurrentIndex(idx)
                combo.currentIndexChanged.connect(
                    lambda _, c=combo, s=sb: s.setValue(c.currentData()) if c.currentData() is not None else None
                )
                sb.valueChanged.connect(
                    lambda val, c=combo: (c.setCurrentIndex(c.findData(val)) if isValid(c) and c.findData(val) >= 0 else None)
                )
                old_layout.addWidget(combo)

            # 3. Entity VNUM pickers (Keys, Portals, Corpses, Switches)
            entity_choices = None
            if norm_type == "container" and i == 2:
                entity_choices = [(-1, "No Key (-1)")] + [
                    (o.vnum, f"[{o.vnum}] {o.short_desc}") for o in self.area.objects
                ]
            elif norm_type == "portal" and i == 3:
                entity_choices = [(0, "None (0)")] + [
                    (r.vnum, f"[{r.vnum}] {r.name}") for r in self.area.rooms
                ]
            elif norm_type == "corpse" and i == 3:
                entity_choices = [(0, "None (0)")] + [
                    (m.vnum, f"[{m.vnum}] {m.short_desc}") for m in self.area.mobiles
                ]
            elif norm_type in ("switch", "lever", "pullchain", "button", "dial") and i == 1:
                entity_choices = [(0, "None (0)")] + [
                    (r.vnum, f"[Room {r.vnum}] {r.name}") for r in self.area.rooms
                ]

            if entity_choices is not None:
                combo = QComboBox()
                for vnum_val, label in entity_choices:
                    combo.addItem(label, vnum_val)
                idx = combo.findData(sb.value())
                if idx >= 0:
                    combo.setCurrentIndex(idx)
                combo.currentIndexChanged.connect(
                    lambda _, c=combo, s=sb: s.setValue(c.currentData()) if c.currentData() is not None else None
                )
                old_layout.addWidget(combo)

            # 4. Inline bitmask checkboxes
            bitmask_map = None
            if norm_type in ("container", "quiver") and i == 1:
                bitmask_map = CONTAINER_FLAGS
            elif norm_type == "furniture" and i == 2:
                bitmask_map = FURNITURE_FLAGS
            elif norm_type == "portal" and i == 2:
                bitmask_map = PORTAL_FLAGS
            elif norm_type == "pipe" and i == 3:
                bitmask_map = PIPE_FLAGS
            elif norm_type in ("switch", "lever", "pullchain", "button", "dial", "trap", "oldtrap") and (
                (norm_type in ("trap", "oldtrap") and i == 2) or (norm_type not in ("trap", "oldtrap") and i == 0)
            ):
                bitmask_map = TRIGGER_FLAGS

            if bitmask_map is not None:
                old_layout.addWidget(BitmaskHelperWidget(bitmask_map, sb))

    def _on_spell_changed(self, obj: ObjectData, slot_idx: int, text: str):
        if not isinstance(obj.spells, list):
            obj.spells = ["NONE", "NONE", "NONE"]
        while len(obj.spells) < 3:
            obj.spells.append("NONE")
        obj.spells[slot_idx] = text.strip() or "NONE"

    def save_to_object(self, obj: ObjectData):
        obj.values = [sb.value() for sb in self.spinboxes]
        if self.spell_combos:
            spells = (list(obj.spells) + ["NONE"] * 3)[:3]
            for slot_idx, combo in self.spell_combos.items():
                spells[slot_idx] = combo.currentText().strip() or "NONE"
            obj.spells = spells
