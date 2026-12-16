# ==============================================================================
# STORM (Smaug Toolkit for Objects, Rooms, & Mobs)
# Copyright (c) 2026 Eric J. Stegner 
#
# Licensed for non-commercial use only. Original headers must remain intact.
# The author would like to hear from you. If you use this project, make modifications, have a bug to report or have suggestions for future updates, send an email with 'STORM' in the subject line to:
#   angstpunk@gmail.com
# ==============================================================================

import copy
import sys
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QSplitter, QTreeWidget, QTreeWidgetItem,
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLineEdit, QTextEdit,
    QSpinBox, QDoubleSpinBox, QComboBox, QCheckBox, QGroupBox, QScrollArea,
    QPushButton, QListWidget, QListWidgetItem, QFileDialog, QMessageBox,
    QStackedWidget, QGridLayout, QLabel, QInputDialog, QTabWidget, QDialog
)

from storm_icon import create_storm_icon, create_storm_pixmap
from smaug_parser import (
    AreaFile, RoomData, MobileData, ObjectData, MudProg,
    parse_area_file, serialize_area_file
)
from smaug_tables import (
    AREA_FLAGS, ROOM_SECTORS, ROOM_FLAGS, EXIT_DIRECTIONS,
    MOB_ACT_FLAGS, AFFECTED_FLAGS, MOB_POSITIONS, MOB_GENDERS,
    OBJ_EXTRA_FLAGS, OBJ_WEAR_FLAGS, ITEM_TYPES, LANGUAGES
)
from smaug_validator import validate_area, ValidationIssue
from smaug_helpers import (
    get_next_free_vnum, dig_room, clone_entity, delete_entity, shift_area_vnums
)
from smaug_dialogs import ExitEditorDialog, ResetEditorDialog, MudProgEditorDialog
from smaug_map import AreaMapWidget
from smaug_advanced_widgets import (
    MobileStatsWidget, MobileShopWidget, ExtraDescListWidget
)
from smaug_affects import ObjectAffectListWidget
from smaug_combat_widgets import ObjectStatsAndSpellsWidget, MobileCombatSkillsWidget
from smaug_color import SmaugAnsiPreviewWidget
from smaug_extra_selectors import (
    MobileAttributesWidget, MobileSavesWidget, MobileBodypartsWidget,
    MobileRepairWidget, ObjectLayersWidget, SPECFUN_LIST
)
from smaug_item_values import ObjectValuesWidget
from smaug_mud_loader import MudContext
from smaug_wheel_guard import install_scroll_wheel_guard
from smaug_reports import AreaReportDialog
from smaug_populate import QuickPopulateDialog
from smaug_walkthrough import AreaWalkthroughDialog


class FlagGridWidget(QGroupBox):
    """Reusable multi-column checkbox grid for SmaugFUSS flag lists."""
    def __init__(self, title: str, available_flags: list[str], cols: int = 4):
        super().__init__(title)
        self.checkboxes: dict[str, QCheckBox] = {}
        grid = QGridLayout(self)
        for idx, flag in enumerate(available_flags):
            cb = QCheckBox(flag)
            self.checkboxes[flag] = cb
            grid.addWidget(cb, idx // cols, idx % cols)

    def set_flags(self, active_flags: list[str]):
        active_set = set(active_flags)
        for flag, cb in self.checkboxes.items():
            cb.blockSignals(True)
            cb.setChecked(flag in active_set)
            cb.blockSignals(False)

    def get_flags(self) -> list[str]:
        return [flag for flag, cb in self.checkboxes.items() if cb.isChecked()]


class MudProgListWidget(QGroupBox):
    """Reusable #MUDPROG list manager for Rooms, Mobiles, and Objects."""
    def __init__(self, on_changed=None, parent=None):
        super().__init__("MudProgs (#MUDPROG)", parent)
        self.on_changed = on_changed
        layout = QVBoxLayout(self)
        self.list_widget = QListWidget()
        self.list_widget.setMaximumHeight(90)
        self.list_widget.itemDoubleClicked.connect(self._edit)
        self._progs: list[MudProg] = []

        btn_row = QHBoxLayout()
        btn_add = QPushButton("Add Prog")
        btn_edit = QPushButton("Edit Prog")
        btn_del = QPushButton("Remove Prog")
        btn_add.clicked.connect(self._add)
        btn_edit.clicked.connect(self._edit)
        btn_del.clicked.connect(self._remove)
        btn_row.addWidget(btn_add)
        btn_row.addWidget(btn_edit)
        btn_row.addWidget(btn_del)

        layout.addWidget(self.list_widget)
        layout.addLayout(btn_row)

    def load_progs(self, progs: list[MudProg]):
        self._progs = progs
        self._refresh()

    def _refresh(self):
        self.list_widget.clear()
        for mp in self._progs:
            self.list_widget.addItem(f"{mp.type} [{mp.arglist}] ({len(mp.comlist.splitlines())} lines)")

    def _add(self):
        dlg = MudProgEditorDialog(parent=self)
        if dlg.exec() == QDialog.Accepted:
            self._progs.append(dlg.prog)
            self._refresh()
            if self.on_changed:
                self.on_changed()

    def _edit(self):
        row = self.list_widget.currentRow()
        if 0 <= row < len(self._progs):
            dlg = MudProgEditorDialog(self._progs[row], parent=self)
            if dlg.exec() == QDialog.Accepted:
                self._refresh()
                if self.on_changed:
                    self.on_changed()

    def _remove(self):
        row = self.list_widget.currentRow()
        if 0 <= row < len(self._progs):
            self._progs.pop(row)
            self._refresh()
            if self.on_changed:
                self.on_changed()


class SmaugEditorWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowIcon(create_storm_icon())
        self.area = AreaFile()
        self.mud_ctx = MudContext.load_saved()
        self.current_path: str | None = None
        self.current_entity = None
        self.dirty = False

        self._undo_stack: list[AreaFile] = []
        self._redo_stack: list[AreaFile] = []

        self._build_menus_and_toolbar()
        self._build_ui()
        self._apply_mud_context()
        self.refresh_tree(expand=False)
        self._update_title()

    # ==========================================
    # 1. Menus, Toolbar & Undo/Redo
    # ==========================================

    def _push_undo(self):
        self._undo_stack.append(copy.deepcopy(self.area))
        if len(self._undo_stack) > 40:
            self._undo_stack.pop(0)
        self._redo_stack.clear()
        self._set_dirty(True)

    def undo(self):
        if not self._undo_stack:
            return
        self._redo_stack.append(copy.deepcopy(self.area))
        self.area = self._undo_stack.pop()
        self._set_dirty(True)
        self.refresh_tree(expand=False)
        self.run_validation()

    def redo(self):
        if not self._redo_stack:
            return
        self._undo_stack.append(copy.deepcopy(self.area))
        self.area = self._redo_stack.pop()
        self._set_dirty(True)
        self.refresh_tree(expand=False)
        self.run_validation()

    def _set_dirty(self, flag: bool):
        self.dirty = flag
        self._update_title()

    def _update_title(self):
        name = self.current_path or self.area.name or "Untitled Area"
        star = "*" if self.dirty else ""
        self.setWindowTitle(f"STORM — Smaug Toolkit for Objects, Rooms, & Mobs [{name}{star}]")

    def _confirm_discard(self) -> bool:
        if not self.dirty:
            return True
        res = QMessageBox.question(
            self,
            "Unsaved Changes",
            "You have unsaved changes. Discard them and continue?",
            QMessageBox.Yes | QMessageBox.No,
        )
        return res == QMessageBox.Yes

    def closeEvent(self, event):
        if self._confirm_discard():
            event.accept()
        else:
            event.ignore()

    def _build_menus_and_toolbar(self):
        menubar = self.menuBar()

        file_menu = menubar.addMenu("&File")
        self._add_action(file_menu, "&New Area", self.new_area, QKeySequence.New)
        self._add_action(file_menu, "&Open .are...", self.open_file, QKeySequence.Open)
        self._add_action(file_menu, "&Save .are", self.save_file, QKeySequence.Save)
        self._add_action(file_menu, "Save .are &As...", self.save_file_as, "Ctrl+Shift+S")
        file_menu.addSeparator()
        self._add_action(file_menu, "Set &MUD Root Folder...", self.choose_mud_root)
        file_menu.addSeparator()
        self._add_action(file_menu, "E&xit", self.close, QKeySequence.Quit)

        edit_menu = menubar.addMenu("&Edit")
        self._add_action(edit_menu, "&Undo", self.undo, QKeySequence.Undo)
        self._add_action(edit_menu, "&Redo", self.redo, QKeySequence.Redo)
        edit_menu.addSeparator()
        self._add_action(edit_menu, "New &Room", lambda: self.create_entity("room"), "Ctrl+R")
        self._add_action(edit_menu, "New &Mobile", lambda: self.create_entity("mobile"), "Ctrl+M")
        self._add_action(edit_menu, "New &Object", lambda: self.create_entity("object"), "Ctrl+I")
        edit_menu.addSeparator()
        self._add_action(edit_menu, "&Clone Selected", self.duplicate_selected, "Ctrl+D")
        self._add_action(edit_menu, "&Delete Selected", self.delete_selected, QKeySequence.Delete)

        tools_menu = menubar.addMenu("&Tools")
        self._add_action(tools_menu, "&Validate Area", self.run_validation, "F5")
        self._add_action(tools_menu, "Area &Balance && Loot Report...", self.open_area_report, "F6")
        self._add_action(tools_menu, "&Walkthrough Playtest Mode...", self.open_walkthrough, "F7")
        self._add_action(tools_menu, "&Shift Area VNUMs...", self.prompt_shift_vnums)

        help_menu = menubar.addMenu("&Help")
        self._add_action(help_menu, "&About STORM", self.show_about)

        tb = self.addToolBar("Main")
        tb.setMovable(False)
        for item in [
            ("Open .are", self.open_file),
            ("Save .are", self.save_file),
            ("Validate", self.run_validation),
            ("Balance Report", self.open_area_report),
            ("Walkthrough", self.open_walkthrough),
            None,
            ("Undo", self.undo),
            ("Redo", self.redo),
            None,
            ("+ Room", lambda: self.create_entity("room")),
            ("+ Mobile", lambda: self.create_entity("mobile")),
            ("+ Object", lambda: self.create_entity("object")),
            ("Clone", self.duplicate_selected),
            ("Delete", self.delete_selected),
        ]:
            if item is None:
                tb.addSeparator()
            else:
                label, slot = item
                act = QAction(label, self)
                act.triggered.connect(slot)
                tb.addAction(act)

    def _add_action(self, menu, text: str, slot, shortcut=None):
        act = QAction(text, self)
        if shortcut:
            act.setShortcut(shortcut)
        act.triggered.connect(slot)
        menu.addAction(act)
        return act

    def _build_ui(self):
        main_splitter = QSplitter(Qt.Vertical)
        top_splitter = QSplitter(Qt.Horizontal)

        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(4, 4, 4, 4)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Filter by VNUM, name, keyword, sector...")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(lambda: self.refresh_tree(self.current_entity, expand=True))
        left_layout.addWidget(self.search_edit)

        self.tree = QTreeWidget()
        self.tree.setHeaderLabel("Area Contents")
        self.tree.setMinimumWidth(280)
        self.tree.currentItemChanged.connect(self._on_tree_select)
        left_layout.addWidget(self.tree)

        top_splitter.addWidget(left_panel)

        self.right_tabs = QTabWidget()

        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_area_page())    # 0
        self.stack.addWidget(self._build_room_page())    # 1
        self.stack.addWidget(self._build_mobile_page())  # 2
        self.stack.addWidget(self._build_object_page())  # 3

        self.map_widget = AreaMapWidget()
        self.map_widget.roomSelected.connect(self._on_map_room_clicked)
        self.map_widget.digRequested.connect(self._on_map_dig_requested)
        self.map_widget.deleteRequested.connect(self._on_map_delete_requested)

        self.right_tabs.addTab(self.stack, "Entity Inspector")
        self.right_tabs.addTab(self.map_widget, "2D World Map")

        top_splitter.addWidget(self.right_tabs)
        top_splitter.setStretchFactor(1, 3)

        self.log_list = QListWidget()
        self.log_list.setMaximumHeight(140)
        self.log_list.itemDoubleClicked.connect(self._on_validation_double_clicked)

        main_splitter.addWidget(top_splitter)
        main_splitter.addWidget(self.log_list)
        self.setCentralWidget(main_splitter)

    def _wrap_scroll(self, widget: QWidget) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(widget)
        return scroll

    # ==========================================
    # 2. Inspector Pages
    # ==========================================

    def _build_area_page(self) -> QScrollArea:
        page = QWidget()
        layout = QVBoxLayout(page)
        form = QFormLayout()

        self.area_name = QLineEdit()
        self.area_author = QLineEdit()
        self.area_credits = QLineEdit()

        vnum_row = QHBoxLayout()
        self.area_min_vnum = QSpinBox()
        self.area_max_vnum = QSpinBox()
        for sb in (self.area_min_vnum, self.area_max_vnum):
            sb.setRange(1, 2_000_000_000)
        btn_shift = QPushButton("Shift All VNUMs...")
        btn_shift.clicked.connect(self.prompt_shift_vnums)
        vnum_row.addWidget(self.area_min_vnum)
        vnum_row.addWidget(QLabel("to"))
        vnum_row.addWidget(self.area_max_vnum)
        vnum_row.addWidget(btn_shift)

        range_row = QHBoxLayout()
        self.area_soft_low = QSpinBox()
        self.area_soft_high = QSpinBox()
        self.area_hard_low = QSpinBox()
        self.area_hard_high = QSpinBox()
        for sb in (self.area_soft_low, self.area_soft_high, self.area_hard_low, self.area_hard_high):
            sb.setRange(0, 200)
        range_row.addWidget(QLabel("Soft:"))
        range_row.addWidget(self.area_soft_low)
        range_row.addWidget(QLabel("-"))
        range_row.addWidget(self.area_soft_high)
        range_row.addWidget(QLabel("  Hard:"))
        range_row.addWidget(self.area_hard_low)
        range_row.addWidget(QLabel("-"))
        range_row.addWidget(self.area_hard_high)

        econ_row = QHBoxLayout()
        self.area_low_econ = QSpinBox()
        self.area_high_econ = QSpinBox()
        for sb in (self.area_low_econ, self.area_high_econ):
            sb.setRange(0, 2_000_000_000)
        econ_row.addWidget(QLabel("Low:"))
        econ_row.addWidget(self.area_low_econ)
        econ_row.addWidget(QLabel("  High:"))
        econ_row.addWidget(self.area_high_econ)

        weather_row = QHBoxLayout()
        self.area_wx = QSpinBox()
        self.area_wy = QSpinBox()
        for sb in (self.area_wx, self.area_wy):
            sb.setRange(-100, 100)
        weather_row.addWidget(QLabel("X:"))
        weather_row.addWidget(self.area_wx)
        weather_row.addWidget(QLabel("  Y:"))
        weather_row.addWidget(self.area_wy)

        self.area_reset_msg = QLineEdit()
        self.area_reset_freq = QSpinBox()
        self.area_reset_freq.setRange(1, 9999)
        self.area_flags = FlagGridWidget("Area Flags", AREA_FLAGS, cols=4)

        form.addRow("Area Name:", self.area_name)
        form.addRow("Author:", self.area_author)
        form.addRow("Credits:", self.area_credits)
        form.addRow("VNUM Bounds:", vnum_row)
        form.addRow("Level Ranges:", range_row)
        form.addRow("Economy Gold:", econ_row)
        form.addRow("Weather Grid:", weather_row)
        form.addRow("Reset Message:", self.area_reset_msg)
        form.addRow("Reset Freq (min):", self.area_reset_freq)

        btn_apply = QPushButton("Apply Area Changes")
        btn_apply.clicked.connect(self._save_area_fields)

        layout.addLayout(form)
        layout.addWidget(self.area_flags)
        layout.addWidget(btn_apply)
        layout.addStretch()
        return self._wrap_scroll(page)

    def _build_room_page(self) -> QScrollArea:
        page = QWidget()
        layout = QVBoxLayout(page)
        form = QFormLayout()

        self.room_vnum = QLabel("-")
        self.room_name = QLineEdit()
        self.room_sector = QComboBox()
        self.room_sector.addItems(ROOM_SECTORS)
        self.room_desc = QTextEdit()
        self.room_desc.setMinimumHeight(100)
        self.room_ansi = SmaugAnsiPreviewWidget(self.room_desc)
        self.room_flags = FlagGridWidget("Room Flags", ROOM_FLAGS, cols=4)

        form.addRow("VNUM:", self.room_vnum)
        form.addRow("Name:", self.room_name)
        form.addRow("Sector:", self.room_sector)
        form.addRow("Description:", self.room_desc)
        form.addRow("ANSI Preview:", self.room_ansi)

        exit_box = QGroupBox("Exits & Quick Dig")
        exit_layout = QVBoxLayout(exit_box)
        self.room_exits_list = QListWidget()
        self.room_exits_list.setMaximumHeight(105)
        self.room_exits_list.itemDoubleClicked.connect(self._edit_room_exit)

        exit_btns = QHBoxLayout()
        btn_add_ex = QPushButton("Add Exit")
        btn_edit_ex = QPushButton("Edit Exit")
        btn_del_ex = QPushButton("Remove Exit")
        btn_add_ex.clicked.connect(self._add_room_exit)
        btn_edit_ex.clicked.connect(self._edit_room_exit)
        btn_del_ex.clicked.connect(self._remove_room_exit)
        exit_btns.addWidget(btn_add_ex)
        exit_btns.addWidget(btn_edit_ex)
        exit_btns.addWidget(btn_del_ex)

        dig_bar = QHBoxLayout()
        self.dig_dir = QComboBox()
        self.dig_dir.addItems(EXIT_DIRECTIONS)
        btn_dig = QPushButton("Dig New Room")
        btn_dig.clicked.connect(self._dig_from_current_room)
        dig_bar.addWidget(QLabel("Quick Dig Direction:"))
        dig_bar.addWidget(self.dig_dir)
        dig_bar.addWidget(btn_dig)

        exit_layout.addWidget(self.room_exits_list)
        exit_layout.addLayout(exit_btns)
        exit_layout.addLayout(dig_bar)

        reset_box = QGroupBox("Room Resets (M / O / G / E / P / D / T)")
        reset_layout = QVBoxLayout(reset_box)
        self.room_resets_list = QListWidget()
        self.room_resets_list.setMaximumHeight(115)
        self.room_resets_list.itemDoubleClicked.connect(self._edit_room_reset)

        reset_btns = QHBoxLayout()
        for label, slot in [
            ("Quick Populate...", self._quick_populate_room),
            ("Add Reset", self._add_room_reset),
            ("Edit Reset", self._edit_room_reset),
            ("Remove", self._remove_room_reset),
            ("Move Up", lambda: self._move_room_reset(-1)),
            ("Move Down", lambda: self._move_room_reset(1)),
        ]:
            b = QPushButton(label)
            b.clicked.connect(slot)
            reset_btns.addWidget(b)

        reset_layout.addWidget(self.room_resets_list)
        reset_layout.addLayout(reset_btns)

        self.room_exdesc = ExtraDescListWidget()
        self.room_progs = MudProgListWidget(on_changed=lambda: self._set_dirty(True))

        btn_apply = QPushButton("Apply Room Changes")
        btn_apply.clicked.connect(self._save_room_fields)

        layout.addLayout(form)
        layout.addWidget(self.room_flags)
        layout.addWidget(exit_box)
        layout.addWidget(reset_box)
        layout.addWidget(self.room_exdesc)
        layout.addWidget(self.room_progs)
        layout.addWidget(btn_apply)
        layout.addStretch()
        return self._wrap_scroll(page)

    def _build_mobile_page(self) -> QScrollArea:
        page = QWidget()
        layout = QVBoxLayout(page)
        form = QFormLayout()

        self.mob_vnum = QLabel("-")
        self.mob_keywords = QLineEdit()
        self.mob_short = QLineEdit()
        self.mob_long = QLineEdit()
        self.mob_desc = QTextEdit()
        self.mob_desc.setMinimumHeight(85)
        self.mob_ansi = SmaugAnsiPreviewWidget(self.mob_desc)

        self.mob_race = QComboBox()
        self.mob_race.setEditable(True)
        self.mob_class = QComboBox()
        self.mob_class.setEditable(True)

        self.mob_gender = QComboBox()
        self.mob_gender.addItems(MOB_GENDERS)
        self.mob_pos = QComboBox()
        self.mob_pos.addItems(MOB_POSITIONS)
        self.mob_defpos = QComboBox()
        self.mob_defpos.addItems(MOB_POSITIONS)
        self.mob_specfun = QComboBox()
        self.mob_specfun.setEditable(True)
        self.mob_specfun.addItems(SPECFUN_LIST)

        self.mob_speaking = QComboBox()
        self.mob_speaking.setEditable(True)
        self.mob_speaking.addItems(LANGUAGES)
        self.mob_speaks = FlagGridWidget("Speaks Languages (Speaks~)", LANGUAGES, cols=5)

        self.mob_attacks = QDoubleSpinBox()
        self.mob_attacks.setRange(0.0, 20.0)

        form.addRow("VNUM:", self.mob_vnum)
        form.addRow("Keywords:", self.mob_keywords)
        form.addRow("Short Desc:", self.mob_short)
        form.addRow("Long Desc:", self.mob_long)
        form.addRow("Description:", self.mob_desc)
        form.addRow("ANSI Preview:", self.mob_ansi)
        form.addRow("Race:", self.mob_race)
        form.addRow("Class:", self.mob_class)
        form.addRow("Gender:", self.mob_gender)
        form.addRow("Position:", self.mob_pos)
        form.addRow("Default Pos:", self.mob_defpos)
        form.addRow("Special Function:", self.mob_specfun)
        form.addRow("Active Speaking:", self.mob_speaking)
        form.addRow("Num Attacks:", self.mob_attacks)

        self.mob_stats = MobileStatsWidget()
        self.mob_attribs = MobileAttributesWidget()
        self.mob_saves = MobileSavesWidget()
        self.mob_combat_skills = MobileCombatSkillsWidget()
        self.mob_bodyparts = MobileBodypartsWidget()
        self.mob_shop = MobileShopWidget()
        self.mob_repair = MobileRepairWidget()
        self.mob_act = FlagGridWidget("Act Flags", MOB_ACT_FLAGS, cols=4)
        self.mob_aff = FlagGridWidget("Affected Flags", AFFECTED_FLAGS, cols=4)
        self.mob_progs = MudProgListWidget(on_changed=lambda: self._set_dirty(True))

        btn_apply = QPushButton("Apply Mobile Changes")
        btn_apply.clicked.connect(self._save_mobile_fields)

        layout.addLayout(form)
        layout.addWidget(self.mob_speaks)
        layout.addWidget(self.mob_stats)
        layout.addWidget(self.mob_attribs)
        layout.addWidget(self.mob_saves)
        layout.addWidget(self.mob_combat_skills)
        layout.addWidget(self.mob_bodyparts)
        layout.addWidget(self.mob_shop)
        layout.addWidget(self.mob_repair)
        layout.addWidget(self.mob_act)
        layout.addWidget(self.mob_aff)
        layout.addWidget(self.mob_progs)
        layout.addWidget(btn_apply)
        layout.addStretch()
        return self._wrap_scroll(page)

    def _build_object_page(self) -> QScrollArea:
        page = QWidget()
        layout = QVBoxLayout(page)
        form = QFormLayout()

        self.obj_vnum = QLabel("-")
        self.obj_keywords = QLineEdit()
        self.obj_short = QLineEdit()
        self.obj_long = QLineEdit()
        self.obj_action = QLineEdit()
        self.obj_type = QComboBox()
        self.obj_type.addItems(ITEM_TYPES)
        self.obj_type.currentTextChanged.connect(self._on_object_type_changed)

        form.addRow("VNUM:", self.obj_vnum)
        form.addRow("Keywords:", self.obj_keywords)
        form.addRow("Short Desc:", self.obj_short)
        form.addRow("Long Desc:", self.obj_long)
        form.addRow("Action Msg:", self.obj_action)
        form.addRow("Item Type:", self.obj_type)

        self.obj_values_widget = ObjectValuesWidget()
        self.obj_stats_spells = ObjectStatsAndSpellsWidget()
        self.obj_affects = ObjectAffectListWidget()
        self.obj_layers = ObjectLayersWidget()
        self.obj_flags = FlagGridWidget("Extra Flags", OBJ_EXTRA_FLAGS, cols=4)
        self.obj_wear = FlagGridWidget("Wear Flags", OBJ_WEAR_FLAGS, cols=4)
        self.obj_exdesc = ExtraDescListWidget()
        self.obj_progs = MudProgListWidget(on_changed=lambda: self._set_dirty(True))

        btn_apply = QPushButton("Apply Object Changes")
        btn_apply.clicked.connect(self._save_object_fields)

        layout.addLayout(form)
        layout.addWidget(self.obj_values_widget)
        layout.addWidget(self.obj_stats_spells)
        layout.addWidget(self.obj_affects)
        layout.addWidget(self.obj_layers)
        layout.addWidget(self.obj_flags)
        layout.addWidget(self.obj_wear)
        layout.addWidget(self.obj_exdesc)
        layout.addWidget(self.obj_progs)
        layout.addWidget(btn_apply)
        layout.addStretch()
        return self._wrap_scroll(page)

    def _on_object_type_changed(self, new_type: str):
        if isinstance(self.current_entity, ObjectData):
            self.obj_values_widget.configure_for_type(self.area, self.current_entity, new_type)

    # ==========================================
    # 3. Room Exit & Reset Dialog Handlers
    # ==========================================

    def _resolve_room_name(self, vnum: int) -> str:
        for r in self.area.rooms:
            if r.vnum == vnum:
                return r.name
        if self.mud_ctx and vnum in self.mud_ctx.external_rooms:
            return self.mud_ctx.external_rooms[vnum]
        return "Unknown Room"

    def _resolve_mob_name(self, vnum: int) -> str:
        for m in self.area.mobiles:
            if m.vnum == vnum:
                return m.short_desc
        if self.mud_ctx and vnum in self.mud_ctx.external_mobiles:
            return self.mud_ctx.external_mobiles[vnum]
        return f"Mob {vnum}"

    def _resolve_obj_name(self, vnum: int) -> str:
        for o in self.area.objects:
            if o.vnum == vnum:
                return o.short_desc
        if self.mud_ctx and vnum in self.mud_ctx.external_objects:
            return self.mud_ctx.external_objects[vnum]
        return f"Obj {vnum}"

    def _refresh_room_lists(self, room: RoomData):
        self.room_exits_list.clear()
        for ex in room.exits:
            dest_name = self._resolve_room_name(ex.to_room)
            key_info = f", Key: {self._resolve_obj_name(ex.key)}" if ex.key > 0 else ""
            self.room_exits_list.addItem(
                f"{ex.direction} -> [{ex.to_room}] {dest_name} (Flags: {', '.join(ex.flags) or 'none'}{key_info})"
            )

        self.room_resets_list.clear()
        for r in room.resets:
            cmd = r.command.upper()
            summary = f"{cmd} {r.extra} {r.arg1} {r.arg2} {r.arg3}"
            if cmd == "M":
                summary += f" — Spawn {self._resolve_mob_name(r.arg1)} (max {r.arg2})"
            elif cmd == "O":
                summary += f" — Place {self._resolve_obj_name(r.arg1)}"
            elif cmd == "G":
                summary += f" — Give {self._resolve_obj_name(r.arg1)}"
            elif cmd == "E":
                summary += f" — Equip {self._resolve_obj_name(r.arg1)} (slot {r.arg3})"
            elif cmd == "P":
                summary += f" — Put {self._resolve_obj_name(r.arg1)} inside {self._resolve_obj_name(r.arg3)}"
            elif cmd == "D":
                dir_name = EXIT_DIRECTIONS[r.arg2] if 0 <= r.arg2 < len(EXIT_DIRECTIONS) else str(r.arg2)
                summary += f" — Door {dir_name} state {r.arg3}"
            self.room_resets_list.addItem(summary)

    def _add_room_exit(self):
        if not isinstance(self.current_entity, RoomData):
            return
        try:
            dlg = ExitEditorDialog(self.area, parent=self)
            if dlg.exec() == QDialog.Accepted:
                self._push_undo()
                self.current_entity.exits.append(dlg.exit_data)
                self._refresh_room_lists(self.current_entity)
                self.map_widget.load_area(self.area, focus_vnum=self.current_entity.vnum)
        except Exception as e:
            QMessageBox.critical(self, "Exit Dialog Error", str(e))

    def _edit_room_exit(self):
        if not isinstance(self.current_entity, RoomData):
            return
        row = self.room_exits_list.currentRow()
        if 0 <= row < len(self.current_entity.exits):
            try:
                self._push_undo()
                dlg = ExitEditorDialog(self.area, self.current_entity.exits[row], parent=self)
                if dlg.exec() == QDialog.Accepted:
                    self._refresh_room_lists(self.current_entity)
                    self.map_widget.load_area(self.area, focus_vnum=self.current_entity.vnum)
                else:
                    self._undo_stack.pop()
            except Exception as e:
                if self._undo_stack:
                    self._undo_stack.pop()
                QMessageBox.critical(self, "Exit Dialog Error", str(e))

    def _remove_room_exit(self):
        if not isinstance(self.current_entity, RoomData):
            return
        row = self.room_exits_list.currentRow()
        if 0 <= row < len(self.current_entity.exits):
            self._push_undo()
            self.current_entity.exits.pop(row)
            self._refresh_room_lists(self.current_entity)
            self.map_widget.load_area(self.area, focus_vnum=self.current_entity.vnum)

    def _quick_populate_room(self):
        if not isinstance(self.current_entity, RoomData):
            return
        try:
            dlg = QuickPopulateDialog(self.area, self.current_entity.vnum, parent=self)
            if dlg.exec() == QDialog.Accepted and dlg.generated_resets:
                self._push_undo()
                self.current_entity.resets.extend(dlg.generated_resets)
                self._refresh_room_lists(self.current_entity)
        except Exception as e:
            QMessageBox.critical(self, "Quick Populate Error", str(e))

    def _add_room_reset(self):
        if not isinstance(self.current_entity, RoomData):
            return
        try:
            dlg = ResetEditorDialog(self.area, self.current_entity.vnum, parent=self)
            if dlg.exec() == QDialog.Accepted:
                self._push_undo()
                self.current_entity.resets.append(dlg.reset_data)
                self._refresh_room_lists(self.current_entity)
        except Exception as e:
            QMessageBox.critical(self, "Add Reset Error", str(e))

    def _edit_room_reset(self):
        if not isinstance(self.current_entity, RoomData):
            return
        row = self.room_resets_list.currentRow()
        if 0 <= row < len(self.current_entity.resets):
            try:
                self._push_undo()
                dlg = ResetEditorDialog(self.area, self.current_entity.vnum, self.current_entity.resets[row], parent=self)
                if dlg.exec() == QDialog.Accepted:
                    self._refresh_room_lists(self.current_entity)
                else:
                    self._undo_stack.pop()
            except Exception as e:
                if self._undo_stack:
                    self._undo_stack.pop()
                QMessageBox.critical(self, "Edit Reset Error", str(e))

    def _remove_room_reset(self):
        if not isinstance(self.current_entity, RoomData):
            return
        row = self.room_resets_list.currentRow()
        if 0 <= row < len(self.current_entity.resets):
            self._push_undo()
            self.current_entity.resets.pop(row)
            self._refresh_room_lists(self.current_entity)

    def _move_room_reset(self, delta: int):
        if not isinstance(self.current_entity, RoomData):
            return
        row = self.room_resets_list.currentRow()
        new_row = row + delta
        resets = self.current_entity.resets
        if 0 <= row < len(resets) and 0 <= new_row < len(resets):
            self._push_undo()
            resets[row], resets[new_row] = resets[new_row], resets[row]
            self._refresh_room_lists(self.current_entity)
            self.room_resets_list.setCurrentRow(new_row)

    # ==========================================
    # 4. Tree Synchronization & Field Binding
    # ==========================================

    def refresh_tree(self, select_entity=None, expand: bool = True):
        query = self.search_edit.text().strip().lower()
        self.tree.blockSignals(True)
        self.tree.clear()

        header_item = QTreeWidgetItem([f"Area: {self.area.name}"])
        header_item.setData(0, Qt.UserRole, ("area", self.area))
        self.tree.addTopLevelItem(header_item)

        rooms_root = QTreeWidgetItem([f"Rooms ({len(self.area.rooms)})"])
        mobiles_root = QTreeWidgetItem([f"Mobiles ({len(self.area.mobiles)})"])
        objects_root = QTreeWidgetItem([f"Objects ({len(self.area.objects)})"])
        self.tree.addTopLevelItems([rooms_root, mobiles_root, objects_root])

        target_item = header_item

        for r in self.area.rooms:
            if query and query not in f"{r.vnum} {r.name} {r.sector}".lower():
                continue
            it = QTreeWidgetItem([f"[{r.vnum}] {r.name}"])
            it.setData(0, Qt.UserRole, ("room", r))
            rooms_root.addChild(it)
            if r is select_entity:
                target_item = it

        for m in self.area.mobiles:
            if query and query not in f"{m.vnum} {m.short_desc} {m.keywords} {m.race}".lower():
                continue
            it = QTreeWidgetItem([f"[{m.vnum}] {m.short_desc}"])
            it.setData(0, Qt.UserRole, ("mobile", m))
            mobiles_root.addChild(it)
            if m is select_entity:
                target_item = it

        for o in self.area.objects:
            if query and query not in f"{o.vnum} {o.short_desc} {o.keywords} {o.item_type}".lower():
                continue
            it = QTreeWidgetItem([f"[{o.vnum}] {o.short_desc}"])
            it.setData(0, Qt.UserRole, ("object", o))
            objects_root.addChild(it)
            if o is select_entity:
                target_item = it

        if expand or query:
            self.tree.expandAll()
        else:
            self.tree.collapseAll()
            if target_item is not header_item and target_item.parent():
                target_item.parent().setExpanded(True)

        self.tree.blockSignals(False)
        self.tree.setCurrentItem(target_item)
        self._on_tree_select(target_item, None)

        focus_vnum = select_entity.vnum if isinstance(select_entity, RoomData) else None
        self.map_widget.load_area(self.area, focus_vnum=focus_vnum)

    def _on_tree_select(self, current: QTreeWidgetItem, _previous):
        if not current:
            return
        payload = current.data(0, Qt.UserRole)
        if not payload:
            return
        kind, entity = payload
        self.current_entity = entity

        if kind == "area":
            self.stack.setCurrentIndex(0)
            self.area_name.setText(self.area.name)
            self.area_author.setText(self.area.author)
            self.area_credits.setText(self.area.credits)
            self.area_min_vnum.setValue(self.area.vnums[0])
            self.area_max_vnum.setValue(self.area.vnums[1])
            rng = (self.area.ranges + [0] * 4)[:4]
            self.area_soft_low.setValue(rng[0])
            self.area_soft_high.setValue(rng[1])
            self.area_hard_low.setValue(rng[2])
            self.area_hard_high.setValue(rng[3])
            self.area_low_econ.setValue(self.area.low_economy)
            self.area_high_econ.setValue(self.area.high_economy)
            self.area_wx.setValue(self.area.weather_x)
            self.area_wy.setValue(self.area.weather_y)
            self.area_reset_msg.setText(self.area.reset_msg)
            self.area_reset_freq.setValue(self.area.reset_freq)
            self.area_flags.set_flags(self.area.flags)

        elif kind == "room":
            if hasattr(self, 'map_widget') and hasattr(self.map_widget, 'highlight_room'):
                target_vnum = getattr(self.current_entity, 'vnum', None)
                if target_vnum is not None:
                    self.map_widget.highlight_room(target_vnum, center_on=True)
            self.stack.setCurrentIndex(1)
            self.room_vnum.setText(str(entity.vnum))
            self.room_name.setText(entity.name)
            self.room_sector.setCurrentText(entity.sector)
            self.room_desc.setPlainText(entity.description)
            self.room_flags.set_flags(entity.flags)
            self._refresh_room_lists(entity)
            self.room_exdesc.load_items(entity.extra_descs)
            self.room_progs.load_progs(entity.mudprogs)

        elif kind == "mobile":
            self.stack.setCurrentIndex(2)
            self.mob_vnum.setText(str(entity.vnum))
            self.mob_keywords.setText(entity.keywords)
            self.mob_short.setText(entity.short_desc)
            self.mob_long.setText(entity.long_desc)
            self.mob_desc.setPlainText(entity.description)
            self.mob_race.setCurrentText(entity.race)
            self.mob_class.setCurrentText(entity.mob_class)
            self.mob_gender.setCurrentText(entity.gender)
            self.mob_pos.setCurrentText(entity.position)
            self.mob_defpos.setCurrentText(entity.def_position or entity.position)
            self.mob_specfun.setCurrentText(entity.specfun or "None")
            self.mob_speaking.setCurrentText(entity.speaking or "common")
            self.mob_speaks.set_flags(entity.speaks)
            self.mob_attacks.setValue(entity.num_attacks)
            self.mob_stats.load_mobile(entity)
            self.mob_attribs.load_mobile(entity)
            self.mob_saves.load_mobile(entity)
            self.mob_combat_skills.load_mobile(entity)
            self.mob_bodyparts.load_mobile(entity)
            self.mob_shop.load_mobile(entity)
            self.mob_repair.load_mobile(entity)
            self.mob_act.set_flags(entity.act_flags)
            self.mob_aff.set_flags(entity.affected_flags)
            self.mob_progs.load_progs(entity.mudprogs)
            self._focus_map_on_mobile(entity)


        elif kind == "object":
            self.stack.setCurrentIndex(3)
            self.obj_vnum.setText(str(entity.vnum))
            self.obj_keywords.setText(entity.keywords)
            self.obj_short.setText(entity.short_desc)
            self.obj_long.setText(entity.long_desc)
            self.obj_action.setText(entity.action_desc)
            self.obj_type.blockSignals(True)
            self.obj_type.setCurrentText(entity.item_type)
            self.obj_type.blockSignals(False)
            self.obj_values_widget.load_object(self.area, entity)
            self.obj_stats_spells.load_object(entity)
            self.obj_affects.load_affects(entity.affects)
            self.obj_layers.load_object(entity)
            self.obj_flags.set_flags(entity.flags)
            self.obj_wear.set_flags(entity.wear_flags)
            self.obj_exdesc.load_items(entity.extra_descs)
            self.obj_progs.load_progs(entity.mudprogs)

    # ==========================================
    # 5. Save Form Changes Back to Dataclasses
    # ==========================================

    def _save_area_fields(self):
        self._push_undo()
        self.area.name = self.area_name.text()
        self.area.author = self.area_author.text()
        self.area.credits = self.area_credits.text()
        self.area.vnums = (self.area_min_vnum.value(), self.area_max_vnum.value())
        self.area.ranges = [
            self.area_soft_low.value(),
            self.area_soft_high.value(),
            self.area_hard_low.value(),
            self.area_hard_high.value(),
        ]
        self.area.low_economy = self.area_low_econ.value()
        self.area.high_economy = self.area_high_econ.value()
        self.area.weather_x = self.area_wx.value()
        self.area.weather_y = self.area_wy.value()
        self.area.reset_msg = self.area_reset_msg.text()
        self.area.reset_freq = self.area_reset_freq.value()
        self.area.flags = self.area_flags.get_flags()
        self.refresh_tree(self.area, expand=False)

    def _save_room_fields(self):
        if isinstance(self.current_entity, RoomData):
            self._push_undo()
            self.current_entity.name = self.room_name.text()
            self.current_entity.sector = self.room_sector.currentText()
            self.current_entity.description = self.room_desc.toPlainText()
            self.current_entity.flags = self.room_flags.get_flags()
            self.refresh_tree(self.current_entity)

    def _save_mobile_fields(self):
        if isinstance(self.current_entity, MobileData):
            self._push_undo()
            self.current_entity.keywords = self.mob_keywords.text()
            self.current_entity.short_desc = self.mob_short.text()
            self.current_entity.long_desc = self.mob_long.text()
            self.current_entity.description = self.mob_desc.toPlainText()
            self.current_entity.race = self.mob_race.currentText()
            self.current_entity.mob_class = self.mob_class.currentText()
            self.current_entity.gender = self.mob_gender.currentText()
            self.current_entity.position = self.mob_pos.currentText()
            self.current_entity.def_position = self.mob_defpos.currentText()
            spec = self.mob_specfun.currentText().strip()
            self.current_entity.specfun = "" if spec in ("", "None") else spec
            self.current_entity.speaking = self.mob_speaking.currentText().strip()
            self.current_entity.speaks = self.mob_speaks.get_flags()
            self.current_entity.num_attacks = self.mob_attacks.value()
            self.mob_stats.save_to_mobile(self.current_entity)
            self.mob_attribs.save_to_mobile(self.current_entity)
            self.mob_saves.save_to_mobile(self.current_entity)
            self.mob_combat_skills.save_to_mobile(self.current_entity)
            self.mob_bodyparts.save_to_mobile(self.current_entity)
            self.mob_shop.save_to_mobile(self.current_entity)
            self.mob_repair.save_to_mobile(self.current_entity)
            self.current_entity.act_flags = self.mob_act.get_flags()
            self.current_entity.affected_flags = self.mob_aff.get_flags()
            self.refresh_tree(self.current_entity)

    def _save_object_fields(self):
        if isinstance(self.current_entity, ObjectData):
            self._push_undo()
            self.current_entity.keywords = self.obj_keywords.text()
            self.current_entity.short_desc = self.obj_short.text()
            self.current_entity.long_desc = self.obj_long.text()
            self.current_entity.action_desc = self.obj_action.text()
            self.current_entity.item_type = self.obj_type.currentText()
            self.obj_stats_spells.save_to_object(self.current_entity)
            self.obj_values_widget.save_to_object(self.current_entity)
            self.obj_layers.save_to_object(self.current_entity)
            self.current_entity.flags = self.obj_flags.get_flags()
            self.current_entity.wear_flags = self.obj_wear.get_flags()
            self.refresh_tree(self.current_entity)

    # ==========================================
    # 6. Map Signals, Entity Actions & Reports
    # ==========================================

    def _iter_rooms_sorted(self):
        rooms_attr = getattr(self.area, 'rooms', [])
        if isinstance(rooms_attr, dict):
            return sorted(rooms_attr.values(), key=lambda r: getattr(r, 'vnum', 0))
        return sorted(rooms_attr, key=lambda r: getattr(r, 'vnum', 0))

    def _focus_map_on_mobile(self, mob):
        if not hasattr(self, 'map_widget') or not hasattr(self.map_widget, 'highlight_room'):
            return
        target_vnum = getattr(mob, 'vnum', None)
        if target_vnum is None:
            return
        for room in self._iter_rooms_sorted():
            for rst in getattr(room, 'resets', []):
                cmd = getattr(rst, 'command', '').upper()
                if cmd == 'M' and getattr(rst, 'arg1', None) == target_vnum:
                    spawn_vnum = getattr(rst, 'arg3', None) or getattr(room, 'vnum', None)
                    if spawn_vnum is not None:
                        self.map_widget.highlight_room(spawn_vnum, center_on=True)
                        return

    def _focus_map_on_object(self, obj):
        if not hasattr(self, 'map_widget') or not hasattr(self.map_widget, 'highlight_room'):
            return
        target_vnum = getattr(obj, 'vnum', None)
        if target_vnum is None:
            return
        for room in self._iter_rooms_sorted():
            for rst in getattr(room, 'resets', []):
                cmd = getattr(rst, 'command', '').upper()
                if cmd in ('O', 'G', 'E', 'P') and getattr(rst, 'arg1', None) == target_vnum:
                    spawn_vnum = getattr(room, 'vnum', None)
                    if spawn_vnum is not None:
                        self.map_widget.highlight_room(spawn_vnum, center_on=True)
                        return

    def _on_map_room_clicked(self, room: RoomData):
        if room is None:
            return
        self.right_tabs.setCurrentIndex(0)
        target_vnum = getattr(room, "vnum", None)
        if target_vnum is None:
            return
        stack = [self.tree.invisibleRootItem()]
        while stack:
            node = stack.pop()
            data = node.data(0, Qt.UserRole)
            if isinstance(data, tuple) and len(data) == 2 and data[0] == "room":
                ent = data[1]
                if getattr(ent, "vnum", None) == target_vnum:
                    parent = node.parent()
                    if parent is not None:
                        parent.setExpanded(True)
                    self.tree.blockSignals(True)
                    self.tree.setCurrentItem(node)
                    self.tree.blockSignals(False)
                    self._on_tree_select(node, None)
                    return
            for i in range(node.childCount()):
                stack.append(node.child(i))
    def _on_map_dig_requested(self, from_vnum: int, direction: str):
        name, ok = QInputDialog.getText(
            self, f"Dig Room ({direction.title()})", "New room name:", text="An Empty Room"
        )
        if not ok or not name.strip():
            return
        self._push_undo()
        new_room, msg = dig_room(self.area, from_vnum, direction, new_name=name.strip())
        if new_room:
            self.refresh_tree(new_room)
        else:
            self._undo_stack.pop()
            QMessageBox.warning(self, "Dig Failed", msg)

    def _on_map_delete_requested(self, room: RoomData):
        self.current_entity = room
        self.delete_selected()

    def create_entity(self, kind: str):
        vnum = get_next_free_vnum(self.area, kind)
        if vnum is None:
            QMessageBox.warning(self, "VNUM Range Full", f"No free {kind} VNUMs available.")
            return

        self._push_undo()
        if kind == "room":
            ent = RoomData(vnum=vnum, name=f"Room {vnum}")
            self.area.rooms.append(ent)
            self.area.rooms.sort(key=lambda x: x.vnum)
        elif kind == "mobile":
            ent = MobileData(vnum=vnum, keywords="mob", short_desc=f"a mobile ({vnum})")
            self.area.mobiles.append(ent)
            self.area.mobiles.sort(key=lambda x: x.vnum)
        else:
            ent = ObjectData(vnum=vnum, keywords="object", short_desc=f"an object ({vnum})")
            self.area.objects.append(ent)
            self.area.objects.sort(key=lambda x: x.vnum)

        self.refresh_tree(ent)

    def duplicate_selected(self):
        if isinstance(self.current_entity, RoomData):
            kind, vnum = "room", self.current_entity.vnum
        elif isinstance(self.current_entity, MobileData):
            kind, vnum = "mobile", self.current_entity.vnum
        elif isinstance(self.current_entity, ObjectData):
            kind, vnum = "object", self.current_entity.vnum
        else:
            return

        self._push_undo()
        clone, msg = clone_entity(self.area, kind, vnum)
        if clone:
            self.refresh_tree(clone)
        else:
            self._undo_stack.pop()
            QMessageBox.warning(self, "Clone Failed", msg)

    def delete_selected(self):
        if isinstance(self.current_entity, RoomData):
            kind, vnum = "room", self.current_entity.vnum
        elif isinstance(self.current_entity, MobileData):
            kind, vnum = "mobile", self.current_entity.vnum
        elif isinstance(self.current_entity, ObjectData):
            kind, vnum = "object", self.current_entity.vnum
        else:
            return

        reply = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Delete {kind} VNUM {vnum} and clean up any dangling exits or resets?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        self._push_undo()
        res = delete_entity(self.area, kind, vnum)
        ok, msg = res if isinstance(res, tuple) else (bool(res), f'Could not delete {kind} {vnum}.')
        if ok:
            self.refresh_tree(self.area, expand=False)
            self.run_validation()
        else:
            self._undo_stack.pop()
            QMessageBox.warning(self, "Delete Failed", msg)

    def _dig_from_current_room(self):
        if not isinstance(self.current_entity, RoomData):
            return
        direction = self.dig_dir.currentText()
        name, ok = QInputDialog.getText(self, "Dig Room", "New room name:", text="An Empty Room")
        if not ok or not name.strip():
            return
        self._push_undo()
        new_room, msg = dig_room(self.area, self.current_entity.vnum, direction, new_name=name.strip())
        if new_room:
            self.refresh_tree(new_room)
        else:
            self._undo_stack.pop()
            QMessageBox.warning(self, "Dig Failed", msg)

    def prompt_shift_vnums(self):
        cur_min, cur_max = self.area.vnums
        new_min, ok = QInputDialog.getInt(
            self,
            "Shift Area VNUMs",
            f"Current range: {cur_min} - {cur_max}\nEnter new starting VNUM:",
            value=cur_min,
            minValue=1,
            maxValue=2_000_000_000,
        )
        if not ok or new_min == cur_min:
            return
        self._push_undo()
        msg = shift_area_vnums(self.area, new_min)
        self.refresh_tree(self.area, expand=False)
        self.run_validation()
        QMessageBox.information(self, "VNUMs Shifted", msg)

    def open_walkthrough(self):
        start_vnum = self.current_entity.vnum if isinstance(self.current_entity, RoomData) else None
        dlg = AreaWalkthroughDialog(self.area, start_vnum=start_vnum, parent=self)
        if hasattr(self, "map_widget") and hasattr(self.map_widget, "highlight_room"):
            dlg.roomVisited.connect(lambda v: self.map_widget.highlight_room(v, center_on=True))
        dlg.exec()

    def open_area_report(self):
        dlg = AreaReportDialog(self.area, parent=self)
        dlg.entitySelected.connect(self._jump_to_entity)
        dlg.exec()

    def _jump_to_entity(self, entity):
        self.search_edit.clear()
        self.refresh_tree(entity, expand=True)
        self.right_tabs.setCurrentIndex(0)

    # ==========================================
    # 7. Validation, MUD Context & File I/O
    # ==========================================

    def run_validation(self) -> bool:
        self.log_list.clear()
        issues = validate_area(self.area, mud_ctx=self.mud_ctx)
        if not issues:
            self.log_list.addItem("OK: No validation issues found.")
            return True

        has_errors = False
        for iss in issues:
            if iss.severity == "ERROR":
                has_errors = True
            item = QListWidgetItem(f"[{iss.severity}] {iss.entity}: {iss.message}")
            item.setData(Qt.UserRole, iss)
            self.log_list.addItem(item)
        return not has_errors

    def _on_validation_double_clicked(self, item: QListWidgetItem):
        iss = item.data(Qt.UserRole)
        if not isinstance(iss, ValidationIssue):
            return
        parts = iss.entity.split()
        if len(parts) < 2 or not parts[1].isdigit():
            return
        kind, vnum = parts[0].lower(), int(parts[1])
        target = None
        if kind == "room":
            target = next((r for r in self.area.rooms if r.vnum == vnum), None)
        elif kind == "mobile":
            target = next((m for m in self.area.mobiles if m.vnum == vnum), None)
        elif kind == "object":
            target = next((o for o in self.area.objects if o.vnum == vnum), None)
        if target:
            self._jump_to_entity(target)

    def choose_mud_root(self):
        folder = QFileDialog.getExistingDirectory(self, "Select SmaugFUSS Server Root Folder")
        if not folder:
            return
        self.mud_ctx = MudContext.from_directory(folder)
        self.mud_ctx.save_config()
        self._apply_mud_context()
        self.run_validation()
        QMessageBox.information(
            self,
            "MUD Data Loaded",
            f"Loaded {len(self.mud_ctx.races)} races, {len(self.mud_ctx.classes)} classes, "
            f"{len(self.mud_ctx.skills)} skills/spells, and {len(self.mud_ctx.external_rooms)} external rooms.",
        )

    def _apply_mud_context(self):
        if not self.mud_ctx:
            return
        if self.mud_ctx.races:
            cur = self.mob_race.currentText()
            self.mob_race.clear()
            self.mob_race.addItems(self.mud_ctx.races)
            self.mob_race.setCurrentText(cur)
        if self.mud_ctx.classes:
            cur = self.mob_class.currentText()
            self.mob_class.clear()
            self.mob_class.addItems(self.mud_ctx.classes)
            self.mob_class.setCurrentText(cur)
        if self.mud_ctx.skills:
            self.obj_values_widget.set_available_spells(self.mud_ctx.skills)
            self.obj_stats_spells.set_available_spells(self.mud_ctx.skills)

    def new_area(self):
        if not self._confirm_discard():
            return
        self.area = AreaFile()
        self.current_path = None
        self._undo_stack.clear()
        self._redo_stack.clear()
        self._set_dirty(False)
        self.refresh_tree(self.area, expand=False)
        self.log_list.clear()

    def open_file(self):
        if not self._confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Open SmaugFUSS Area", "", "Area Files (*.are);;All Files (*)"
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="latin-1") as f:
                self.area = parse_area_file(f.read())
            self.current_path = path
            self._undo_stack.clear()
            self._redo_stack.clear()
            self._set_dirty(False)
            self.refresh_tree(self.area, expand=False)
            self.run_validation()
        except Exception as e:
            QMessageBox.critical(self, "Load Error", str(e))

    def save_file(self):
        if not self.current_path:
            self.save_file_as()
            return
        self._write_to_path(self.current_path)

    def save_file_as(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Save SmaugFUSS Area", self.current_path or "newarea.are", "Area Files (*.are)"
        )
        if path:
            self._write_to_path(path)

    def _write_to_path(self, path: str):
        if not self.run_validation():
            reply = QMessageBox.question(
                self,
                "Validation Errors",
                "This area has validation ERRORS that may prevent SmaugFUSS from booting cleanly. Save anyway?",
                QMessageBox.Yes | QMessageBox.No,
            )
            if reply == QMessageBox.No:
                return
        try:
            content = serialize_area_file(self.area)
            with open(path, "w", encoding="latin-1", newline="\n") as f:
                f.write(content)
            self.current_path = path
            self._set_dirty(False)
        except Exception as e:
            QMessageBox.critical(self, "Save Error", str(e))

    def show_about(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("About STORM")
        dlg.resize(440, 260)
        layout = QVBoxLayout(dlg)

        icon_lbl = QLabel()
        icon_lbl.setPixmap(create_storm_pixmap(72))
        icon_lbl.setAlignment(Qt.AlignCenter)

        info = QLabel(
            "<h3>STORM — Smaug Toolkit for Objects, Rooms, & Mobs</h3>"
            "<p>SmaugFUSS v1.9.9 Visual Area & OLC Editor v1.0.0</p>"
            "<p><b>Copyright (c) 2026 Eric J. Stegner</b><br>"
            "</p>"
            "<p>Non-commercial use only. Original headers must remain intact.<br>"
            "Send inquires to: <b>angstpunk@gmail.com</b></p>"
        )
        info.setAlignment(Qt.AlignCenter)
        info.setWordWrap(True)

        btn_ok = QPushButton("Close")
        btn_ok.clicked.connect(dlg.accept)

        layout.addWidget(icon_lbl)
        layout.addWidget(info)
        layout.addWidget(btn_ok)
        dlg.exec()



    def _set_mud_root_folder(self):
        folder = QFileDialog.getExistingDirectory(self, 'Select SmaugFUSS Server Root Folder')
        if not folder:
            return
        try:
            self.mud_ctx = MudContext.from_mud_root(folder)
            self.mud_ctx.save_config()
            self._apply_mud_context()
            msg = (
                f'Loaded MUD server data from:{chr(10)}{folder}{chr(10)}{chr(10)}'
                f'Races: {len(self.mud_ctx.races)}{chr(10)}'
                f'Classes: {len(self.mud_ctx.classes)}{chr(10)}'
                f'Skills/Spells: {len(self.mud_ctx.skills)}{chr(10)}'
                f'External Areas: {len(self.mud_ctx.area_files)}'
            )
            QMessageBox.information(self, 'MUD Root Loaded', msg)
        except Exception as exc:
            QMessageBox.warning(self, 'MUD Root Load Error', f'Failed to load MUD directory:{chr(10)}{exc}')

    def _apply_mud_context(self):
        if not getattr(self, 'mud_ctx', None):
            return
        if hasattr(self, 'mob_race') and self.mud_ctx.races:
            cur = self.mob_race.currentText()
            self.mob_race.clear()
            self.mob_race.addItems(self.mud_ctx.races)
            if cur:
                self.mob_race.setCurrentText(cur)
        if hasattr(self, 'mob_class') and self.mud_ctx.classes:
            cur = self.mob_class.currentText()
            self.mob_class.clear()
            self.mob_class.addItems(self.mud_ctx.classes)
            if cur:
                self.mob_class.setCurrentText(cur)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = SmaugEditorWindow()
    guard = install_scroll_wheel_guard(app)
    win.show()
    sys.exit(app.exec())
