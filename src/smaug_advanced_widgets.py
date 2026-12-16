# Copyright (c) 2026 Eric J. Stegner 
# STORM (Smaug Toolkit for Objects, Rooms, & Mobs)
# Non-commercial use only. Keep original headers intact.
# Submit modified source copies or patches to angstpunk@gmail.com.

from __future__ import annotations
from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QGroupBox,
    QCheckBox, QSpinBox, QComboBox, QListWidget, QListWidgetItem,
    QPushButton, QDialog, QDialogButtonBox, QLineEdit, QPlainTextEdit,
    QLabel, QGridLayout, QMessageBox
)

from smaug_parser import MobileData, ShopData, ExtraDesc
from smaug_tables import ITEM_TYPES


ITEM_TYPE_ID_MAP: dict[int, str] = {
    0: "None",
    1: "Light",
    2: "Scroll",
    3: "Wand",
    4: "Staff",
    5: "Weapon",
    6: "Fireweapon",
    7: "Missile",
    8: "Treasure",
    9: "Armor",
    10: "Potion",
    11: "Worn",
    12: "Furniture",
    13: "Trash",
    14: "Oldtrap",
    15: "Container",
    16: "Note",
    17: "Drinkcon",
    18: "Key",
    19: "Food",
    20: "Money",
    21: "Pen",
    22: "Boat",
    23: "Corpse",
    24: "Corpse_pc",
    25: "Fountain",
    26: "Pill",
    27: "Blood",
    28: "Bloodstain",
    29: "Scraps",
    30: "Pipe",
    31: "Herbcon",
    32: "Herb",
    33: "Incense",
    34: "Fire",
    35: "Book",
    36: "Switch",
    37: "Lever",
    38: "Pullchain",
    39: "Button",
    40: "Dial",
    41: "Rune",
    42: "Runepouch",
    43: "Match",
    44: "Trap",
    45: "Map",
    46: "Portal",
    47: "Paper",
    48: "Tinder",
    49: "Lockpick",
    50: "Spike",
    51: "Disease",
    52: "Oil",
    53: "Fuel",
    54: "Empty1",
    55: "Empty2",
    56: "Missileweapon",
    57: "Projectile",
    58: "Quiver",
    59: "Shovel",
    60: "Salve",
    61: "Cook",
    62: "Keyring",
    63: "Odor",
    64: "Chance",
    65: "Drinkmix",
}


def _populate_buy_type_combo(combo: QComboBox) -> None:
    combo.clear()
    known_ids = set(ITEM_TYPE_ID_MAP.keys())
    for idx, name in enumerate(ITEM_TYPES):
        if idx not in known_ids and name:
            ITEM_TYPE_ID_MAP[idx] = name.capitalize()

    for type_id in sorted(ITEM_TYPE_ID_MAP.keys()):
        label = f"{type_id} - {ITEM_TYPE_ID_MAP[type_id]}"
        combo.addItem(label, type_id)


class MobileStatsWidget(QGroupBox):
    """Editor for Mobile Stats1-Stats4 (Alignment, Level, THAC0, AC, HitDice, DamDice, Gold, Exp, etc.)."""
    changed = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__("Combat & Core Stats (Stats1 - Stats4)", parent)
        grid = QGridLayout(self)

        self.align_spin = self._make_spin(-1000, 1000, 0)
        self.level_spin = self._make_spin(1, 200, 1)
        self.thac0_spin = self._make_spin(-100, 100, 20)
        self.ac_spin = self._make_spin(-500, 500, 0)
        self.gold_spin = self._make_spin(0, 2_000_000_000, 0)
        self.exp_spin = self._make_spin(-1, 2_000_000_000, 0)

        self.hit_num_spin = self._make_spin(0, 10000, 1)
        self.hit_size_spin = self._make_spin(0, 10000, 8)
        self.hit_plus_spin = self._make_spin(-10000, 1000000, 0)

        self.dam_num_spin = self._make_spin(0, 1000, 1)
        self.dam_size_spin = self._make_spin(0, 1000, 4)
        self.dam_plus_spin = self._make_spin(-1000, 10000, 0)

        self.num_attacks_spin = self._make_spin(0, 50, 0)
        self.hitroll_spin = self._make_spin(-1000, 1000, 0)
        self.damroll_spin = self._make_spin(-1000, 1000, 0)
        self.height_spin = self._make_spin(0, 5000, 0)
        self.weight_spin = self._make_spin(0, 100000, 0)

        grid.addWidget(QLabel("Level:"), 0, 0)
        grid.addWidget(self.level_spin, 0, 1)
        grid.addWidget(QLabel("Alignment:"), 0, 2)
        grid.addWidget(self.align_spin, 0, 3)
        grid.addWidget(QLabel("Armor Class (AC):"), 0, 4)
        grid.addWidget(self.ac_spin, 0, 5)

        grid.addWidget(QLabel("THAC0:"), 1, 0)
        grid.addWidget(self.thac0_spin, 1, 1)
        grid.addWidget(QLabel("Gold:"), 1, 2)
        grid.addWidget(self.gold_spin, 1, 3)
        grid.addWidget(QLabel("Experience:"), 1, 4)
        grid.addWidget(self.exp_spin, 1, 5)

        grid.addWidget(QLabel("HP Dice (Num):"), 2, 0)
        grid.addWidget(self.hit_num_spin, 2, 1)
        grid.addWidget(QLabel("HP Dice (Sides):"), 2, 2)
        grid.addWidget(self.hit_size_spin, 2, 3)
        grid.addWidget(QLabel("HP Bonus (+):"), 2, 4)
        grid.addWidget(self.hit_plus_spin, 2, 5)

        grid.addWidget(QLabel("Dam Dice (Num):"), 3, 0)
        grid.addWidget(self.dam_num_spin, 3, 1)
        grid.addWidget(QLabel("Dam Dice (Sides):"), 3, 2)
        grid.addWidget(self.dam_size_spin, 3, 3)
        grid.addWidget(QLabel("Dam Bonus (+):"), 3, 4)
        grid.addWidget(self.dam_plus_spin, 3, 5)

        grid.addWidget(QLabel("Num Attacks:"), 4, 0)
        grid.addWidget(self.num_attacks_spin, 4, 1)
        grid.addWidget(QLabel("Hitroll:"), 4, 2)
        grid.addWidget(self.hitroll_spin, 4, 3)
        grid.addWidget(QLabel("Damroll:"), 4, 4)
        grid.addWidget(self.damroll_spin, 4, 5)

        grid.addWidget(QLabel("Height:"), 5, 0)
        grid.addWidget(self.height_spin, 5, 1)
        grid.addWidget(QLabel("Weight:"), 5, 2)
        grid.addWidget(self.weight_spin, 5, 3)

    def _make_spin(self, low: int, high: int, val: int) -> QSpinBox:
        sb = QSpinBox()
        sb.setRange(low, high)
        sb.setValue(val)
        sb.valueChanged.connect(lambda _: self.changed.emit())
        return sb

    def load_mobile(self, mob: MobileData) -> None:
        s1 = (mob.stats1 + [0] * 6)[:6]
        s2 = (mob.stats2 + [0] * 3)[:3]
        s3 = (mob.stats3 + [0] * 3)[:3]
        s4 = (mob.stats4 + [0] * 5)[:5]

        widgets = [
            (self.align_spin, s1[0]), (self.level_spin, s1[1]), (self.thac0_spin, s1[2]),
            (self.ac_spin, s1[3]), (self.gold_spin, s1[4]), (self.exp_spin, s1[5]),
            (self.hit_num_spin, s2[0]), (self.hit_size_spin, s2[1]), (self.hit_plus_spin, s2[2]),
            (self.dam_num_spin, s3[0]), (self.dam_size_spin, s3[1]), (self.dam_plus_spin, s3[2]),
            (self.num_attacks_spin, s4[0]), (self.hitroll_spin, s4[1]), (self.damroll_spin, s4[2]),
            (self.height_spin, s4[3]), (self.weight_spin, s4[4]),
        ]
        for w, v in widgets:
            w.blockSignals(True)
            w.setValue(int(v))
            w.blockSignals(False)

    def apply_to_mobile(self, mob: MobileData) -> None:
        mob.stats1 = [
            self.align_spin.value(),
            self.level_spin.value(),
            self.thac0_spin.value(),
            self.ac_spin.value(),
            self.gold_spin.value(),
            self.exp_spin.value(),
        ]
        mob.stats2 = [
            self.hit_num_spin.value(),
            self.hit_size_spin.value(),
            self.hit_plus_spin.value(),
        ]
        mob.stats3 = [
            self.dam_num_spin.value(),
            self.dam_size_spin.value(),
            self.dam_plus_spin.value(),
        ]
        mob.stats4 = [
            self.num_attacks_spin.value(),
            self.hitroll_spin.value(),
            self.damroll_spin.value(),
            self.height_spin.value(),
            self.weight_spin.value(),
        ]


class MobileShopWidget(QGroupBox):
    """Editor for Mobile #SHOP sub-block with human-readable item-type dropdowns."""
    changed = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__("Shopkeeper Settings (#SHOP)", parent)
        layout = QVBoxLayout(self)

        self.enabled_cb = QCheckBox("This mobile is a Shopkeeper")
        self.enabled_cb.toggled.connect(self._on_toggled)
        layout.addWidget(self.enabled_cb)

        self.form_container = QWidget()
        form = QFormLayout(self.form_container)

        buy_row = QHBoxLayout()
        self.buy_combos: list[QComboBox] = []
        for _ in range(5):
            cb = QComboBox()
            _populate_buy_type_combo(cb)
            cb.currentIndexChanged.connect(lambda _: self.changed.emit())
            self.buy_combos.append(cb)
            buy_row.addWidget(cb)
        form.addRow("Buys Item Types:", buy_row)

        prof_row = QHBoxLayout()
        self.profit_buy_spin = QSpinBox()
        self.profit_buy_spin.setRange(0, 1000)
        self.profit_buy_spin.setValue(120)
        self.profit_buy_spin.setSuffix("%")
        self.profit_buy_spin.valueChanged.connect(lambda _: self.changed.emit())

        self.profit_sell_spin = QSpinBox()
        self.profit_sell_spin.setRange(0, 1000)
        self.profit_sell_spin.setValue(50)
        self.profit_sell_spin.setSuffix("%")
        self.profit_sell_spin.valueChanged.connect(lambda _: self.changed.emit())

        prof_row.addWidget(QLabel("Sell Markup (ProfitBuy):"))
        prof_row.addWidget(self.profit_buy_spin)
        prof_row.addWidget(QLabel("Buyback Rate (ProfitSell):"))
        prof_row.addWidget(self.profit_sell_spin)
        form.addRow("Profit Margins:", prof_row)

        hours_row = QHBoxLayout()
        self.open_hour_spin = QSpinBox()
        self.open_hour_spin.setRange(0, 23)
        self.open_hour_spin.setValue(0)
        self.open_hour_spin.valueChanged.connect(lambda _: self.changed.emit())

        self.close_hour_spin = QSpinBox()
        self.close_hour_spin.setRange(0, 23)
        self.close_hour_spin.setValue(23)
        self.close_hour_spin.valueChanged.connect(lambda _: self.changed.emit())

        hours_row.addWidget(QLabel("Opens at Hour:"))
        hours_row.addWidget(self.open_hour_spin)
        hours_row.addWidget(QLabel("Closes at Hour:"))
        hours_row.addWidget(self.close_hour_spin)
        form.addRow("Operating Hours:", hours_row)

        layout.addWidget(self.form_container)
        self.form_container.setEnabled(False)

    def _on_toggled(self, checked: bool) -> None:
        self.form_container.setEnabled(checked)
        self.changed.emit()

    def _set_combo_by_type_id(self, combo: QComboBox, type_id: int) -> None:
        combo.blockSignals(True)
        idx = combo.findData(type_id)
        if idx < 0:
            combo.addItem(f"{type_id} - Custom Type ({type_id})", type_id)
            idx = combo.findData(type_id)
        combo.setCurrentIndex(idx)
        combo.blockSignals(False)

    def load_mobile(self, mob: MobileData) -> None:
        shop = getattr(mob, "shop", None)
        self.enabled_cb.blockSignals(True)
        if shop is None:
            self.enabled_cb.setChecked(False)
            self.form_container.setEnabled(False)
            for cb in self.buy_combos:
                self._set_combo_by_type_id(cb, 0)
            self.profit_buy_spin.setValue(120)
            self.profit_sell_spin.setValue(50)
            self.open_hour_spin.setValue(0)
            self.close_hour_spin.setValue(23)
        else:
            self.enabled_cb.setChecked(True)
            self.form_container.setEnabled(True)
            btypes = (list(getattr(shop, "buy_types", [])) + [0] * 5)[:5]
            for cb, val in zip(self.buy_combos, btypes):
                self._set_combo_by_type_id(cb, int(val))
            self.profit_buy_spin.setValue(int(getattr(shop, "profit_buy", 120)))
            self.profit_sell_spin.setValue(int(getattr(shop, "profit_sell", 50)))
            self.open_hour_spin.setValue(int(getattr(shop, "open_hour", 0)))
            self.close_hour_spin.setValue(int(getattr(shop, "close_hour", 23)))
        self.enabled_cb.blockSignals(False)

    def apply_to_mobile(self, mob: MobileData) -> None:
        if not self.enabled_cb.isChecked():
            mob.shop = None
            return
        mob.shop = ShopData(
            buy_types=[int(cb.currentData() or 0) for cb in self.buy_combos],
            profit_buy=self.profit_buy_spin.value(),
            profit_sell=self.profit_sell_spin.value(),
            open_hour=self.open_hour_spin.value(),
            close_hour=self.close_hour_spin.value(),
        )


class ExtraDescDialog(QDialog):
    """Modal editor for a single #EXDESC keyword + description entry."""

    def __init__(self, exdesc: ExtraDesc | None = None, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle("Extra Description (#EXDESC)")
        self.resize(480, 320)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.keywords_edit = QLineEdit()
        self.keywords_edit.setPlaceholderText("e.g. sign plaque altar")
        form.addRow("Keywords:", self.keywords_edit)

        self.desc_edit = QPlainTextEdit()
        self.desc_edit.setPlaceholderText("Text displayed when a player looks at these keywords...")
        form.addRow("Description:", self.desc_edit)

        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        if exdesc is not None:
            self.keywords_edit.setText(exdesc.keywords)
            self.desc_edit.setPlainText(exdesc.description)

    def _validate_and_accept(self) -> None:
        if not self.keywords_edit.text().strip():
            QMessageBox.warning(self, "Missing Keywords", "Please enter at least one keyword.")
            return
        self.accept()

    def get_exdesc(self) -> ExtraDesc:
        return ExtraDesc(
            keywords=self.keywords_edit.text().strip(),
            description=self.desc_edit.toPlainText().rstrip(),
        )


class ExtraDescListWidget(QGroupBox):
    """Reusable list + Add/Edit/Delete controls for #EXDESC blocks on Rooms and Objects."""
    changed = Signal()

    def __init__(self, title: str = "Extra Descriptions (#EXDESC)", parent: QWidget | None = None):
        super().__init__(title, parent)
        self._items: list[ExtraDesc] = []

        layout = QVBoxLayout(self)
        self.list_widget = QListWidget()
        self.list_widget.setMaximumHeight(120)
        self.list_widget.itemDoubleClicked.connect(lambda _: self._edit_selected())
        layout.addWidget(self.list_widget)

        btn_row = QHBoxLayout()
        add_btn = QPushButton("Add ExtraDesc")
        edit_btn = QPushButton("Edit")
        del_btn = QPushButton("Delete")
        add_btn.clicked.connect(self._add_item)
        edit_btn.clicked.connect(self._edit_selected)
        del_btn.clicked.connect(self._delete_selected)
        btn_row.addWidget(add_btn)
        btn_row.addWidget(edit_btn)
        btn_row.addWidget(del_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

    def load_items(self, items: list[ExtraDesc]) -> None:
        self._items = list(items)
        self._refresh_list()

    def get_items(self) -> list[ExtraDesc]:
        return list(self._items)

    def _refresh_list(self) -> None:
        self.list_widget.clear()
        for ed in self._items:
            preview = ed.description.replace("\n", " ").strip()
            if len(preview) > 55:
                preview = preview[:52] + "..."
            item = QListWidgetItem(f"[{ed.keywords}] — {preview}")
            self.list_widget.addItem(item)

    def _add_item(self) -> None:
        dlg = ExtraDescDialog(parent=self)
        if dlg.exec() == QDialog.Accepted:
            self._items.append(dlg.get_exdesc())
            self._refresh_list()
            self.changed.emit()

    def _edit_selected(self) -> None:
        row = self.list_widget.currentRow()
        if row < 0 or row >= len(self._items):
            return
        dlg = ExtraDescDialog(self._items[row], parent=self)
        if dlg.exec() == QDialog.Accepted:
            self._items[row] = dlg.get_exdesc()
            self._refresh_list()
            self.changed.emit()

    def _delete_selected(self) -> None:
        row = self.list_widget.currentRow()
        if row < 0 or row >= len(self._items):
            return
        del self._items[row]
        self._refresh_list()
        self.changed.emit()
