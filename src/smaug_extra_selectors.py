# ==============================================================================
# STORM (Smaug Toolkit for Objects, Rooms, & Mobs)
# Copyright (c) 2026 Eric J. Stegner 
#
# Licensed for non-commercial use only. Original headers must remain intact.
# The author would like to hear from you. If you use this project, make modifications, have a bug to report or have suggestions for future updates, send an email with 'STORM' in the subject line to:
#   angstpunk@gmail.com
# ==============================================================================

from PySide6.QtWidgets import (
    QGroupBox, QFormLayout, QHBoxLayout, QGridLayout,
    QSpinBox, QCheckBox, QComboBox, QLabel
)
from smaug_parser import MobileData, ObjectData, RepairData
from smaug_tables import ITEM_TYPES

SPECFUN_LIST = [
    "None",
    "spec_breath_any",
    "spec_breath_acid",
    "spec_breath_fire",
    "spec_breath_frost",
    "spec_breath_gas",
    "spec_breath_lightning",
    "spec_cast_adept",
    "spec_cast_cleric",
    "spec_cast_mage",
    "spec_cast_undead",
    "spec_executioner",
    "spec_fido",
    "spec_guard",
    "spec_janitor",
    "spec_mayor",
    "spec_poison",
    "spec_thief",
]

BODYPART_FLAGS = [
    "head", "arms", "legs", "heart", "brains", "guts",
    "hands", "feet", "fingers", "ear", "eye", "long_tongue",
    "eyestalks", "tentacles", "fins", "wings", "tail", "scales",
    "claws", "fangs", "horns", "tusks", "tailattack", "sharpscales",
    "beak", "haunches", "hooves", "paws", "forelegs", "feathers",
]

CLOTHING_LAYERS = [
    (1,   "Layer 1 (Underwear / Skin)"),
    (2,   "Layer 2 (Shirt / Tunic)"),
    (4,   "Layer 3 (Vest / Jerkin)"),
    (8,   "Layer 4 (Armor / Mail)"),
    (16,  "Layer 5 (Surcoat / Tabard)"),
    (32,  "Layer 6 (Cloak / Mantle)"),
    (64,  "Layer 7 (Outer Robe)"),
    (128, "Layer 8 (Over-Garment)"),
]

REPAIR_SHOP_TYPES = [
    (1, "1 - Standard Smith / Repair"),
    (2, "2 - Magical Recharge"),
]


class MobileAttributesWidget(QGroupBox):
    """7 primary attributes (STR, INT, WIS, DEX, CON, CHA, LCK) from Attribs."""
    ATTR_NAMES = ["STR", "INT", "WIS", "DEX", "CON", "CHA", "LCK"]

    def __init__(self, parent=None):
        super().__init__("Primary Attributes (Attribs)", parent)
        row = QHBoxLayout(self)
        self.spins: list[QSpinBox] = []
        for name in self.ATTR_NAMES:
            row.addWidget(QLabel(f"{name}:"))
            sb = QSpinBox()
            sb.setRange(1, 30)
            sb.setValue(13)
            self.spins.append(sb)
            row.addWidget(sb)

    def load_mobile(self, mob: MobileData):
        vals = (mob.attribs + [13] * 7)[:7]
        for sb, v in zip(self.spins, vals):
            sb.setValue(v)

    def save_to_mobile(self, mob: MobileData):
        mob.attribs = [sb.value() for sb in self.spins]


class MobileSavesWidget(QGroupBox):
    """5 SmaugFUSS saving throws from Saves."""
    SAVE_NAMES = [
        "Poison/Death",
        "Wand",
        "Para/Petri",
        "Breath",
        "Spell/Staff",
    ]

    def __init__(self, parent=None):
        super().__init__("Saving Throws (Saves)", parent)
        row = QHBoxLayout(self)
        self.spins: list[QSpinBox] = []
        for name in self.SAVE_NAMES:
            row.addWidget(QLabel(f"{name}:"))
            sb = QSpinBox()
            sb.setRange(-100, 100)
            sb.setValue(0)
            self.spins.append(sb)
            row.addWidget(sb)

    def load_mobile(self, mob: MobileData):
        vals = (mob.saves + [0] * 5)[:5]
        for sb, v in zip(self.spins, vals):
            sb.setValue(v)

    def save_to_mobile(self, mob: MobileData):
        mob.saves = [sb.value() for sb in self.spins]


class MobileBodypartsWidget(QGroupBox):
    """Multi-column checkbox grid for Mobile Bodyparts~."""
    def __init__(self, parent=None):
        super().__init__("Bodyparts (Bodyparts~)", parent)
        grid = QGridLayout(self)
        self.checks: dict[str, QCheckBox] = {}
        for idx, part in enumerate(BODYPART_FLAGS):
            cb = QCheckBox(part)
            self.checks[part] = cb
            grid.addWidget(cb, idx // 5, idx % 5)

    def load_mobile(self, mob: MobileData):
        active = set(mob.bodyparts)
        for part, cb in self.checks.items():
            cb.blockSignals(True)
            cb.setChecked(part in active)
            cb.blockSignals(False)

    def save_to_mobile(self, mob: MobileData):
        mob.bodyparts = [part for part, cb in self.checks.items() if cb.isChecked()]


class MobileRepairWidget(QGroupBox):
    """Toggleable #REPAIR block editor for smiths and rechargers."""
    def __init__(self, parent=None):
        super().__init__("Repair / Recharge Smith (#REPAIR)", parent)
        self.setCheckable(True)
        self.setChecked(False)
        form = QFormLayout(self)

        self.fix_combos: list[QComboBox] = []
        fix_row = QHBoxLayout()
        for _ in range(3):
            cb = QComboBox()
            cb.addItem("0 - None", 0)
            for idx, itype in enumerate(ITEM_TYPES):
                if idx > 0:
                    cb.addItem(f"{idx} - {itype.title()}", idx)
            self.fix_combos.append(cb)
            fix_row.addWidget(cb)

        self.profit_fix = QSpinBox()
        self.profit_fix.setRange(1, 1000)
        self.profit_fix.setValue(100)

        self.shop_type = QComboBox()
        for val, label in REPAIR_SHOP_TYPES:
            self.shop_type.addItem(label, val)

        self.open_hour = QSpinBox()
        self.open_hour.setRange(0, 23)
        self.close_hour = QSpinBox()
        self.close_hour.setRange(0, 23)
        self.close_hour.setValue(23)

        form.addRow("Fixable Item Types (3 slots):", fix_row)
        form.addRow("Repair Cost % (ProfitFix):", self.profit_fix)
        form.addRow("Smith Mode (ShopType):", self.shop_type)
        form.addRow("Open Hour (0-23):", self.open_hour)
        form.addRow("Close Hour (0-23):", self.close_hour)

    def load_mobile(self, mob: MobileData):
        if mob.repair is None:
            self.setChecked(False)
            return
        self.setChecked(True)
        types = (mob.repair.fix_types + [0] * 3)[:3]
        for cb, val in zip(self.fix_combos, types):
            idx = cb.findData(val)
            cb.setCurrentIndex(idx if idx >= 0 else 0)
        self.profit_fix.setValue(mob.repair.profit_fix)
        s_idx = self.shop_type.findData(mob.repair.shop_type)
        self.shop_type.setCurrentIndex(s_idx if s_idx >= 0 else 0)
        self.open_hour.setValue(mob.repair.open_hour)
        self.close_hour.setValue(mob.repair.close_hour)

    def save_to_mobile(self, mob: MobileData):
        if not self.isChecked():
            mob.repair = None
            return
        mob.repair = RepairData(
            fix_types=[cb.currentData() for cb in self.fix_combos],
            profit_fix=self.profit_fix.value(),
            shop_type=self.shop_type.currentData(),
            open_hour=self.open_hour.value(),
            close_hour=self.close_hour.value(),
        )


class ObjectLayersWidget(QGroupBox):
    """Bitmask checkboxes for Object Clothing Layers (Layers)."""
    def __init__(self, parent=None):
        super().__init__("Clothing Layers (Layers Bitmask)", parent)
        grid = QGridLayout(self)
        self.checks: list[tuple[int, QCheckBox]] = []
        for idx, (bit, label) in enumerate(CLOTHING_LAYERS):
            cb = QCheckBox(label)
            self.checks.append((bit, cb))
            grid.addWidget(cb, idx // 4, idx % 4)

    def load_object(self, obj: ObjectData):
        mask = int(obj.layers or 0)
        for bit, cb in self.checks:
            cb.blockSignals(True)
            cb.setChecked(bool(mask & bit))
            cb.blockSignals(False)

    def save_to_object(self, obj: ObjectData):
        mask = 0
        for bit, cb in self.checks:
            if cb.isChecked():
                mask |= bit
        obj.layers = mask
