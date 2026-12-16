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
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QComboBox,
    QSpinBox, QGroupBox, QTableWidget, QHeaderView,
    QPushButton, QTabWidget, QWidget, QDialogButtonBox
)
from smaug_parser import AreaFile, ResetData

try:
    from smaug_tables import WEAR_LOCATIONS
except ImportError:
    WEAR_LOCATIONS = {
        0: "Light",
        1: "Finger (Left)",
        2: "Finger (Right)",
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
        14: "Wrist (Left)",
        15: "Wrist (Right)",
        16: "Wield",
        17: "Hold",
        18: "Dual Wield",
        19: "Ears",
        20: "Eyes",
        21: "Missile Wield",
        22: "Back",
        23: "Face",
        24: "Ankle (Left)",
        25: "Ankle (Right)",
    }


class QuickPopulateDialog(QDialog):
    """One-stop builder dialog to spawn a mobile with gear or fill a room container."""

    def __init__(self, area: AreaFile, room_vnum: int, parent=None):
        super().__init__(parent)
        self.area = area
        self.room_vnum = room_vnum
        self.generated_resets: list[ResetData] = []

        self.setWindowTitle(f"Quick Populate Room [{room_vnum}]")
        self.resize(760, 520)

        layout = QVBoxLayout(self)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_mob_tab(), "Spawn Mobile + Gear (M / E / G)")
        self.tabs.addTab(self._build_container_tab(), "Fill Room Container (O / P)")
        layout.addWidget(self.tabs)

        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(self._on_accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

    def _build_mob_tab(self) -> QWidget:
        tab = QWidget()
        vlayout = QVBoxLayout(tab)

        form = QFormLayout()
        self.mob_combo = QComboBox()
        for m in self.area.mobiles:
            self.mob_combo.addItem(f"[{m.vnum}] {m.short_desc}", m.vnum)
        if not self.area.mobiles:
            self.mob_combo.addItem("(No mobiles in area yet)", 0)

        self.mob_limit = QSpinBox()
        self.mob_limit.setRange(1, 999)
        self.mob_limit.setValue(1)

        form.addRow("Mobile to Spawn:", self.mob_combo)
        form.addRow("Max Mob Limit:", self.mob_limit)
        vlayout.addLayout(form)

        gear_box = QGroupBox("Inventory & Equipped Items (Automatically ordered after M reset)")
        g_layout = QVBoxLayout(gear_box)

        self.gear_table = QTableWidget(0, 3)
        self.gear_table.setHorizontalHeaderLabels(["Object", "Mode (Give vs Equip)", "Wear Slot (if Equipped)"])
        self.gear_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.gear_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.gear_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)

        row_btns = QHBoxLayout()
        btn_add = QPushButton("+ Add Item Row")
        btn_del = QPushButton("Remove Selected Row")
        btn_add.clicked.connect(self._add_gear_row)
        btn_del.clicked.connect(lambda: self._remove_selected_row(self.gear_table))
        row_btns.addWidget(btn_add)
        row_btns.addWidget(btn_del)
        row_btns.addStretch()

        g_layout.addWidget(self.gear_table)
        g_layout.addLayout(row_btns)
        vlayout.addWidget(gear_box)
        return tab

    def _build_container_tab(self) -> QWidget:
        tab = QWidget()
        vlayout = QVBoxLayout(tab)

        form = QFormLayout()
        self.container_combo = QComboBox()
        containers = [o for o in self.area.objects if o.item_type == "container"]
        other_objs = [o for o in self.area.objects if o.item_type != "container"]

        for o in containers:
            self.container_combo.addItem(f"[{o.vnum}] {o.short_desc} (container)", o.vnum)
        for o in other_objs:
            self.container_combo.addItem(f"[{o.vnum}] {o.short_desc} ({o.item_type})", o.vnum)
        if not self.area.objects:
            self.container_combo.addItem("(No objects in area yet)", 0)

        self.container_limit = QSpinBox()
        self.container_limit.setRange(1, 999)
        self.container_limit.setValue(1)

        form.addRow("Container Object (O):", self.container_combo)
        form.addRow("Max Container Limit:", self.container_limit)
        vlayout.addLayout(form)

        contents_box = QGroupBox("Items Placed Inside Container (P resets)")
        c_layout = QVBoxLayout(contents_box)

        self.contents_table = QTableWidget(0, 2)
        self.contents_table.setHorizontalHeaderLabels(["Item to Put Inside", "Max Limit"])
        self.contents_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.contents_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)

        row_btns = QHBoxLayout()
        btn_add = QPushButton("+ Add Content Item")
        btn_del = QPushButton("Remove Selected Row")
        btn_add.clicked.connect(self._add_content_row)
        btn_del.clicked.connect(lambda: self._remove_selected_row(self.contents_table))
        row_btns.addWidget(btn_add)
        row_btns.addWidget(btn_del)
        row_btns.addStretch()

        c_layout.addWidget(self.contents_table)
        c_layout.addLayout(row_btns)
        vlayout.addWidget(contents_box)
        return tab

    def _make_obj_combo(self) -> QComboBox:
        cb = QComboBox()
        for o in self.area.objects:
            cb.addItem(f"[{o.vnum}] {o.short_desc}", o.vnum)
        if not self.area.objects:
            cb.addItem("(No objects in area)", 0)
        return cb

    def _add_gear_row(self):
        row = self.gear_table.rowCount()
        self.gear_table.insertRow(row)

        obj_cb = self._make_obj_combo()
        mode_cb = QComboBox()
        mode_cb.addItem("Equip on Mob (E)", "E")
        mode_cb.addItem("Give to Inventory (G)", "G")

        wear_cb = QComboBox()
        for loc_id, loc_name in WEAR_LOCATIONS.items():
            wear_cb.addItem(f"{loc_id} - {loc_name}", loc_id)

        mode_cb.currentIndexChanged.connect(
            lambda _idx, m=mode_cb, w=wear_cb: w.setEnabled(m.currentData() == "E")
        )

        self.gear_table.setCellWidget(row, 0, obj_cb)
        self.gear_table.setCellWidget(row, 1, mode_cb)
        self.gear_table.setCellWidget(row, 2, wear_cb)

    def _add_content_row(self):
        row = self.contents_table.rowCount()
        self.contents_table.insertRow(row)

        obj_cb = self._make_obj_combo()
        lim_sb = QSpinBox()
        lim_sb.setRange(1, 999)
        lim_sb.setValue(1)

        self.contents_table.setCellWidget(row, 0, obj_cb)
        self.contents_table.setCellWidget(row, 1, lim_sb)

    def _remove_selected_row(self, table: QTableWidget):
        row = table.currentRow()
        if row >= 0:
            table.removeRow(row)

    def _on_accept(self):
        self.generated_resets.clear()
        if self.tabs.currentIndex() == 0:
            mob_vnum = self.mob_combo.currentData() or 0
            if mob_vnum > 0:
                self.generated_resets.append(
                    ResetData("M", 0, mob_vnum, self.mob_limit.value(), self.room_vnum)
                )
                for r in range(self.gear_table.rowCount()):
                    obj_cb = self.gear_table.cellWidget(r, 0)
                    mode_cb = self.gear_table.cellWidget(r, 1)
                    wear_cb = self.gear_table.cellWidget(r, 2)
                    obj_vnum = obj_cb.currentData() if obj_cb else 0
                    if obj_vnum <= 0:
                        continue
                    mode = mode_cb.currentData()
                    if mode == "E":
                        slot = wear_cb.currentData() if wear_cb else 0
                        self.generated_resets.append(ResetData("E", 1, obj_vnum, 1, slot))
                    else:
                        self.generated_resets.append(ResetData("G", 1, obj_vnum, 1, 0))
        else:
            cont_vnum = self.container_combo.currentData() or 0
            if cont_vnum > 0:
                self.generated_resets.append(
                    ResetData("O", 0, cont_vnum, self.container_limit.value(), self.room_vnum)
                )
                for r in range(self.contents_table.rowCount()):
                    obj_cb = self.contents_table.cellWidget(r, 0)
                    lim_sb = self.contents_table.cellWidget(r, 1)
                    obj_vnum = obj_cb.currentData() if obj_cb else 0
                    if obj_vnum <= 0:
                        continue
                    limit = lim_sb.value() if lim_sb else 1
                    self.generated_resets.append(ResetData("P", 1, obj_vnum, limit, cont_vnum))

        self.accept()
