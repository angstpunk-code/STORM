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

import csv
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget,
    QTableWidget, QTableWidgetItem, QHeaderView, QPushButton,
    QLabel, QFileDialog, QMessageBox
)
from smaug_parser import AreaFile
from smaug_affects import APPLY_TYPES


class NumericTableItem(QTableWidgetItem):
    """QTableWidgetItem that sorts numerically rather than alphabetically."""
    def __init__(self, display_text: str, sort_value: float | int):
        super().__init__(display_text)
        self._sort_value = sort_value
        self.setFlags(self.flags() & ~Qt.ItemIsEditable)

    def __lt__(self, other):
        if isinstance(other, NumericTableItem):
            return self._sort_value < other._sort_value
        return super().__lt__(other)


class AreaReportDialog(QDialog):
    """Interactive balance, loot, economy, and orphan entity audit dialog."""
    entitySelected = Signal(object)

    def __init__(self, area: AreaFile, parent=None):
        super().__init__(parent)
        self.area = area
        self.setWindowTitle(f"Area Balance & Loot Report — {area.name}")
        self.resize(1020, 640)

        layout = QVBoxLayout(self)

        self.summary_label = QLabel()
        self.summary_label.setStyleSheet(
            "font-weight: bold; padding: 8px; background: #1e293b; color: #f8fafc; border-radius: 4px;"
        )
        layout.addWidget(self.summary_label)

        self.tabs = QTabWidget()
        self.mob_table = self._create_table([
            "VNUM", "Short Description", "Level", "HP Range", "Damage", "AC", "Gold", "Spawns", "Flags"
        ])
        self.obj_table = self._create_table([
            "VNUM", "Short Description", "Type", "Level", "Weight", "Cost", "Stat Affects", "Spawns"
        ])
        self.orphan_table = self._create_table([
            "Kind", "VNUM", "Name / Short Description", "Audit Note"
        ])

        self.tabs.addTab(self.mob_table, "Mobiles & Difficulty")
        self.tabs.addTab(self.obj_table, "Objects & Loot")
        self.tabs.addTab(self.orphan_table, "Unreferenced / Orphans")
        layout.addWidget(self.tabs)

        btn_row = QHBoxLayout()
        hint = QLabel("Tip: Click any column header to sort. Double-click any row to jump to that entity.")
        hint.setStyleSheet("color: #64748b;")
        btn_export = QPushButton("Export Current Tab to CSV...")
        btn_close = QPushButton("Close")
        btn_export.clicked.connect(self._export_csv)
        btn_close.clicked.connect(self.accept)

        btn_row.addWidget(hint)
        btn_row.addStretch()
        btn_row.addWidget(btn_export)
        btn_row.addWidget(btn_close)
        layout.addLayout(btn_row)

        self._populate()

    def _create_table(self, headers: list[str]) -> QTableWidget:
        tbl = QTableWidget(0, len(headers))
        tbl.setHorizontalHeaderLabels(headers)
        tbl.setSortingEnabled(True)
        tbl.setSelectionBehavior(QTableWidget.SelectRows)
        tbl.setAlternatingRowColors(True)
        tbl.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        tbl.horizontalHeader().setStretchLastSection(True)
        tbl.cellDoubleClicked.connect(lambda r, _c, t=tbl: self._on_row_double_clicked(t, r))
        return tbl

    def _populate(self):
        mob_spawns: dict[int, int] = {m.vnum: 0 for m in self.area.mobiles}
        obj_spawns: dict[int, int] = {o.vnum: 0 for o in self.area.objects}
        referenced_objs: set[int] = set()

        for room in self.area.rooms:
            for ex in room.exits:
                if ex.key > 0:
                    referenced_objs.add(ex.key)
            for res in room.resets:
                cmd = res.command.upper()
                if cmd == "M" and res.arg1 in mob_spawns:
                    mob_spawns[res.arg1] += 1
                elif cmd in ("O", "G", "E", "P") and res.arg1 in obj_spawns:
                    obj_spawns[res.arg1] += 1
                    referenced_objs.add(res.arg1)
                if cmd == "P" and res.arg3 > 0:
                    referenced_objs.add(res.arg3)

        for obj in self.area.objects:
            if obj.item_type == "container" and len(obj.values) > 2 and obj.values[2] > 0:
                referenced_objs.add(obj.values[2])

        self.mob_table.setSortingEnabled(False)
        total_mob_gold = 0
        for mob in self.area.mobiles:
            row = self.mob_table.rowCount()
            self.mob_table.insertRow(row)

            s1 = (mob.stats1 + [0] * 8)[:8]
            s2 = (mob.stats2 + [0] * 6)[:6]
            s3 = (mob.stats3 + [0] * 4)[:4]
            s4 = (mob.stats4 + [0] * 4)[:4]

            gold = s1[1]
            level = s2[0]
            hp_min = s2[1] + s2[3]
            hp_max = (s2[1] * max(1, s2[2])) + s2[3]
            hp_str = f"{s2[1]}d{s2[2]}+{s2[3]} ({hp_min}-{hp_max})"
            dam_str = f"{s3[0]}d{s3[1]}+{s3[2]}"
            ac = s4[0]
            spawns = mob_spawns.get(mob.vnum, 0)
            total_mob_gold += gold * spawns

            vnum_item = NumericTableItem(str(mob.vnum), mob.vnum)
            vnum_item.setData(Qt.UserRole, mob)

            flags_summary = ", ".join(mob.act_flags[:4]) + ("..." if len(mob.act_flags) > 4 else "")
            if mob.shop:
                flags_summary = "[SHOP] " + flags_summary
            if mob.repair:
                flags_summary = "[REPAIR] " + flags_summary

            self.mob_table.setItem(row, 0, vnum_item)
            self.mob_table.setItem(row, 1, self._text_item(mob.short_desc))
            self.mob_table.setItem(row, 2, NumericTableItem(str(level), level))
            self.mob_table.setItem(row, 3, NumericTableItem(hp_str, hp_max))
            self.mob_table.setItem(row, 4, NumericTableItem(dam_str, s3[0] * max(1, s3[1]) + s3[2]))
            self.mob_table.setItem(row, 5, NumericTableItem(str(ac), ac))
            self.mob_table.setItem(row, 6, NumericTableItem(f"{gold:,}", gold))
            self.mob_table.setItem(row, 7, NumericTableItem(str(spawns), spawns))
            self.mob_table.setItem(row, 8, self._text_item(flags_summary))
        self.mob_table.setSortingEnabled(True)

        self.obj_table.setSortingEnabled(False)
        for obj in self.area.objects:
            row = self.obj_table.rowCount()
            self.obj_table.insertRow(row)

            st = (obj.stats + [0] * 5)[:5]
            weight, cost, level = st[0], st[1], st[3]
            spawns = obj_spawns.get(obj.vnum, 0)

            aff_parts = []
            for aff in obj.affects:
                parts = aff.split()
                if len(parts) >= 2 and parts[0].lstrip("-").isdigit():
                    code = int(parts[0])
                    mod = parts[1]
                    name = APPLY_TYPES.get(code, f"Apply#{code}")
                    prefix = "+" if not mod.startswith("-") else ""
                    aff_parts.append(f"{prefix}{mod} {name}")
            aff_str = ", ".join(aff_parts) if aff_parts else "-"

            vnum_item = NumericTableItem(str(obj.vnum), obj.vnum)
            vnum_item.setData(Qt.UserRole, obj)

            self.obj_table.setItem(row, 0, vnum_item)
            self.obj_table.setItem(row, 1, self._text_item(obj.short_desc))
            self.obj_table.setItem(row, 2, self._text_item(obj.item_type))
            self.obj_table.setItem(row, 3, NumericTableItem(str(level), level))
            self.obj_table.setItem(row, 4, NumericTableItem(str(weight), weight))
            self.obj_table.setItem(row, 5, NumericTableItem(f"{cost:,}", cost))
            self.obj_table.setItem(row, 6, self._text_item(aff_str))
            self.obj_table.setItem(row, 7, NumericTableItem(str(spawns), spawns))
        self.obj_table.setSortingEnabled(True)

        self.orphan_table.setSortingEnabled(False)
        orphan_count = 0
        for mob in self.area.mobiles:
            if mob_spawns.get(mob.vnum, 0) == 0:
                self._add_orphan_row("Mobile", mob.vnum, mob.short_desc, "Never spawned by any 'M' reset", mob)
                orphan_count += 1

        for obj in self.area.objects:
            if obj_spawns.get(obj.vnum, 0) == 0 and obj.vnum not in referenced_objs:
                self._add_orphan_row("Object", obj.vnum, obj.short_desc, "Never spawned by O/G/E/P reset or used as a key", obj)
                orphan_count += 1

        for room in self.area.rooms:
            has_in = any(
                ex.to_room == room.vnum
                for other in self.area.rooms if other.vnum != room.vnum
                for ex in other.exits
            )
            if not has_in and not room.exits:
                self._add_orphan_row("Room", room.vnum, room.name, "Isolated room (no incoming or outgoing exits)", room)
                orphan_count += 1
        self.orphan_table.setSortingEnabled(True)

        self.summary_label.setText(
            f"Rooms: {len(self.area.rooms)}   |   "
            f"Mobiles: {len(self.area.mobiles)} ({sum(mob_spawns.values())} active spawns)   |   "
            f"Objects: {len(self.area.objects)} ({sum(obj_spawns.values())} active spawns)   |   "
            f"Total Mob Gold/Reset: {total_mob_gold:,}   |   "
            f"Orphans Found: {orphan_count}"
        )

    def _add_orphan_row(self, kind: str, vnum: int, name: str, note: str, entity):
        row = self.orphan_table.rowCount()
        self.orphan_table.insertRow(row)
        kind_item = self._text_item(kind)
        kind_item.setData(Qt.UserRole, entity)
        self.orphan_table.setItem(row, 0, kind_item)
        self.orphan_table.setItem(row, 1, NumericTableItem(str(vnum), vnum))
        self.orphan_table.setItem(row, 2, self._text_item(name))
        self.orphan_table.setItem(row, 3, self._text_item(note))

    def _text_item(self, text: str) -> QTableWidgetItem:
        it = QTableWidgetItem(text)
        it.setFlags(it.flags() & ~Qt.ItemIsEditable)
        return it

    def _on_row_double_clicked(self, table: QTableWidget, row: int):
        item = table.item(row, 0)
        if item:
            entity = item.data(Qt.UserRole)
            if entity is not None:
                self.entitySelected.emit(entity)
                self.accept()

    def _export_csv(self):
        tbl = self.tabs.currentWidget()
        if not isinstance(tbl, QTableWidget):
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export Report to CSV", "area_report.csv", "CSV Files (*.csv)")
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                headers = [tbl.horizontalHeaderItem(c).text() for c in range(tbl.columnCount())]
                writer.writerow(headers)
                for r in range(tbl.rowCount()):
                    writer.writerow([tbl.item(r, c).text() if tbl.item(r, c) else "" for c in range(tbl.columnCount())])
            QMessageBox.information(self, "Export Complete", f"Report exported to:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Export Error", str(e))
