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
    QGroupBox, QVBoxLayout, QHBoxLayout, QFormLayout, QSpinBox,
    QComboBox, QTabWidget, QWidget, QGridLayout, QCheckBox, QLabel
)
from smaug_parser import MobileData, ObjectData
from smaug_tables import RIS_FLAGS

MOB_ATTACK_FLAGS = [
    "bite", "claws", "tail", "sting", "punch", "kick", "trip", "bash",
    "stun", "gouge", "backstab", "feed", "drain", "firebreath",
    "frostbreath", "acidbreath", "lightningbreath", "gasbreath", "poison",
    "nastypoison", "gaze", "blindness", "causeserious", "earthquake",
    "causecritical", "curse", "flamestrike", "harm", "fireball",
    "colorspray", "weaken", "spiralblast", "pounce"
]

MOB_DEFENSE_FLAGS = [
    "parry", "dodge", "heal", "curelight", "cureserious", "curecritical",
    "dispelmagic", "dispelevil", "sanctuary", "fireshield", "shockshield",
    "shield", "bless", "stoneskin", "teleport", "monsum1", "monsum2",
    "monsum3", "monsum4", "disarm", "iceshield", "grip", "truesight",
    "acidmist", "venomshield"
]

SMAUG_SPELLS = [
    "NONE",
    "acid blast", "aqua breath", "armor", "astral walk", "bless",
    "blindness", "burning hands", "call lightning", "cause critical",
    "cause light", "cause serious", "change sex", "charm person",
    "chill touch", "colour spray", "continual light", "control weather",
    "create food", "create spring", "create water", "cure blindness",
    "cure critical", "cure light", "cure poison", "cure serious",
    "curse", "detect evil", "detect hidden", "detect invis",
    "detect magic", "detect poison", "detect traps", "dispel evil",
    "dispel magic", "dream", "earthquake", "enchant weapon",
    "energy drain", "faerie fire", "faerie fog", "farsight",
    "fireball", "fireshield", "flamestrike", "float", "fly",
    "gate", "giant strength", "harm", "heal", "iceshield",
    "identify", "infravision", "invis", "know alignment",
    "lightning bolt", "locate object", "magic missile", "mass invis",
    "pass door", "poison", "protection", "refresh", "remove curse",
    "remove invis", "remove trap", "sanctuary", "scry", "shield",
    "shocking grasp", "shockshield", "sleep", "stone skin",
    "summon", "teleport", "true sight", "ventriloquate",
    "weaken", "word of recall"
]


class _CheckGridTab(QWidget):
    def __init__(self, flags: list[str], cols: int = 4):
        super().__init__()
        self.checks: dict[str, QCheckBox] = {}
        grid = QGridLayout(self)
        for idx, flag in enumerate(flags):
            cb = QCheckBox(flag)
            self.checks[flag] = cb
            grid.addWidget(cb, idx // cols, idx % cols)

    def set_flags(self, active: list[str]):
        active_set = set(active)
        for flag, cb in self.checks.items():
            cb.blockSignals(True)
            cb.setChecked(flag in active_set)
            cb.blockSignals(False)

    def get_flags(self) -> list[str]:
        return [flag for flag, cb in self.checks.items() if cb.isChecked()]


class MobileCombatSkillsWidget(QGroupBox):
    """Tabbed multi-select checkbox grids for Mobile Attacks, Defenses, and RIS flags."""
    def __init__(self, parent=None):
        super().__init__("Combat Skills & Resistances", parent)
        layout = QVBoxLayout(self)
        self.tabs = QTabWidget()

        self.attacks_tab = _CheckGridTab(MOB_ATTACK_FLAGS, cols=4)
        self.defenses_tab = _CheckGridTab(MOB_DEFENSE_FLAGS, cols=4)
        self.resist_tab = _CheckGridTab(RIS_FLAGS, cols=4)
        self.immune_tab = _CheckGridTab(RIS_FLAGS, cols=4)
        self.suscept_tab = _CheckGridTab(RIS_FLAGS, cols=4)

        self.tabs.addTab(self.attacks_tab, "Attacks")
        self.tabs.addTab(self.defenses_tab, "Defenses")
        self.tabs.addTab(self.resist_tab, "Resist")
        self.tabs.addTab(self.immune_tab, "Immune")
        self.tabs.addTab(self.suscept_tab, "Suscept")

        layout.addWidget(self.tabs)

    def load_mobile(self, mob: MobileData):
        self.attacks_tab.set_flags(mob.attacks)
        self.defenses_tab.set_flags(mob.defenses)
        self.resist_tab.set_flags(mob.resist)
        self.immune_tab.set_flags(mob.immune)
        self.suscept_tab.set_flags(mob.suscept)

    def save_to_mobile(self, mob: MobileData):
        mob.attacks = self.attacks_tab.get_flags()
        mob.defenses = self.defenses_tab.get_flags()
        mob.resist = self.resist_tab.get_flags()
        mob.immune = self.immune_tab.get_flags()
        mob.suscept = self.suscept_tab.get_flags()


class ObjectStatsAndSpellsWidget(QGroupBox):
    """Editors for Object physical Stats (Weight, Cost, Rent, Level, Cond) and Spells."""
    def __init__(self, parent=None):
        super().__init__("Physical Stats & Magical Spells (Stats / Spells)", parent)
        form = QFormLayout(self)

        self.weight_spin = self._make_spin(0, 100000, 1)
        self.cost_spin = self._make_spin(0, 2_000_000_000, 0)
        self.rent_spin = self._make_spin(-1, 2_000_000_000, 0)
        self.level_spin = self._make_spin(0, 200, 0)
        self.cond_spin = self._make_spin(0, 100, 100)

        stat_row = QHBoxLayout()
        for lbl_txt, sb in [
            ("Weight:", self.weight_spin),
            ("Cost:", self.cost_spin),
            ("Rent:", self.rent_spin),
            ("Level:", self.level_spin),
            ("Cond:", self.cond_spin),
        ]:
            stat_row.addWidget(QLabel(lbl_txt))
            stat_row.addWidget(sb)

        form.addRow("Stats:", stat_row)

        self.spell_combos: list[QComboBox] = []
        spell_row = QHBoxLayout()
        for _ in range(3):
            cb = QComboBox()
            cb.setEditable(True)
            cb.addItems(SMAUG_SPELLS)
            self.spell_combos.append(cb)
            spell_row.addWidget(cb)

        form.addRow("Spells (Slots 1-3):", spell_row)

    def _make_spin(self, lo: int, hi: int, val: int) -> QSpinBox:
        sb = QSpinBox()
        sb.setRange(lo, hi)
        sb.setValue(val)
        return sb

    def load_object(self, obj: ObjectData):
        st = (obj.stats + [0] * 5)[:5]
        self.weight_spin.setValue(st[0])
        self.cost_spin.setValue(st[1])
        self.rent_spin.setValue(st[2])
        self.level_spin.setValue(st[3])
        self.cond_spin.setValue(st[4])

        spells = (obj.spells + ["NONE"] * 3)[:3]
        for cb, sp in zip(self.spell_combos, spells):
            cb.setCurrentText(sp or "NONE")

    def save_to_object(self, obj: ObjectData):
        obj.stats = [
            self.weight_spin.value(),
            self.cost_spin.value(),
            self.rent_spin.value(),
            self.level_spin.value(),
            self.cond_spin.value(),
        ]
        obj.spells = [cb.currentText().strip() or "NONE" for cb in self.spell_combos]
