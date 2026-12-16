# STORM (Smaug Toolkit for Objects, Rooms, & Mobs)
# Copyright (c) 2026 Eric J. Stegner 
# Non-commercial use only. Keep original headers intact.
# Submit modified versions to angstpunk@gmail.com.

from __future__ import annotations

import json
import os
from collections import deque
from typing import Dict, List, Optional, Set, Tuple

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QPainter,
    QPen,
    QPolygonF,
    QWheelEvent,
)
from PySide6.QtWidgets import (
    QComboBox,
    QGraphicsEllipseItem,
    QGraphicsItem,
    QGraphicsLineItem,
    QGraphicsPolygonItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsSimpleTextItem,
    QGraphicsView,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from smaug_parser import AreaFile, RoomData

LAYOUT_CACHE_FILE = "storm_map_layouts.json"

SECTOR_COLORS: Dict[str, str] = {
    "inside": "#64748b",
    "city": "#94a3b8",
    "field": "#4ade80",
    "forest": "#15803d",
    "hills": "#a3e635",
    "mountain": "#78716c",
    "water_swim": "#38bdf8",
    "water_noswim": "#0284c7",
    "underwater": "#1e3a8a",
    "air": "#bae6fd",
    "desert": "#facc15",
    "dunno": "#a855f7",
    "oceanfloor": "#172554",
    "underground": "#44403c",
    "lava": "#ef4444",
    "swamp": "#3f6212",
}

DIR_DELTAS: Dict[str, Tuple[int, int, int]] = {
    "north": (0, -1, 0),
    "south": (0, 1, 0),
    "east": (1, 0, 0),
    "west": (-1, 0, 0),
    "northeast": (1, -1, 0),
    "northwest": (-1, -1, 0),
    "southeast": (1, 1, 0),
    "southwest": (-1, 1, 0),
    "up": (0, 0, 1),
    "down": (0, 0, -1),
}

CELL_SIZE = 136
NODE_W = 96
NODE_H = 58


class RoomNodeItem(QGraphicsRectItem):
    def __init__(
        self,
        room: RoomData,
        gx: int,
        gy: int,
        gz: int,
        map_widget: "AreaMapWidget",
        has_mob: bool = False,
        has_obj: bool = False,
        has_shop: bool = False,
        has_prog: bool = False,
    ):
        super().__init__(0, 0, NODE_W, NODE_H)
        self.room = room
        self.gx = gx
        self.gy = gy
        self.gz = gz
        self.map_widget = map_widget
        self.is_highlighted = False
        self._drag_start_pos = QPointF()

        self.setFlag(QGraphicsItem.ItemIsMovable, True)
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setFlag(QGraphicsItem.ItemSendsGeometryChanges, True)
        self.setZValue(10)

        sec = (room.sector or "city").strip().lower()
        base_hex = SECTOR_COLORS.get(sec, "#64748b")
        self.base_color = QColor(base_hex)
        self.setBrush(QBrush(self.base_color.darker(140)))
        self._apply_border()

        vnum_txt = QGraphicsSimpleTextItem(f"[{room.vnum}]", self)
        vnum_txt.setFont(QFont("Consolas", 8, QFont.Bold))
        vnum_txt.setBrush(QBrush(QColor("#f8fafc")))
        vnum_txt.setPos(6, 4)

        raw_name = (room.name or "Unnamed").strip()
        short_name = raw_name if len(raw_name) <= 13 else raw_name[:12] + "…"
        name_txt = QGraphicsSimpleTextItem(short_name, self)
        name_txt.setFont(QFont("Segoe UI", 8))
        name_txt.setBrush(QBrush(QColor("#e2e8f0")))
        name_txt.setPos(6, 20)

        sec_txt = QGraphicsSimpleTextItem(sec[:12], self)
        sec_txt.setFont(QFont("Segoe UI", 7))
        sec_txt.setBrush(QBrush(QColor("#cbd5e1")))
        sec_txt.setPos(6, 38)

        badges: List[str] = []
        if has_mob:
            badges.append("#ef4444")
        if has_obj:
            badges.append("#22c55e")
        if has_shop:
            badges.append("#facc15")
        if has_prog:
            badges.append("#c084fc")

        for idx, b_color in enumerate(badges):
            dot = QGraphicsEllipseItem(NODE_W - 12 - (idx * 10), 6, 7, 7, self)
            dot.setBrush(QBrush(QColor(b_color)))
            dot.setPen(QPen(QColor("#0f172a"), 1))

        exit_summary = ", ".join(
            f"{e.direction}->{e.to_room}" for e in room.exits
        ) or "None"
        self.setToolTip(
            f"Room {room.vnum}: {raw_name}\n"
            f"Sector: {sec}\n"
            f"Exits: {exit_summary}\n"
            f"Resets: {len(room.resets)} | Progs: {len(room.mudprogs)}"
        )

        self.snap_to_grid(gx, gy)

    def _apply_border(self) -> None:
        if self.is_highlighted:
            self.setPen(QPen(QColor("#facc15"), 3.5))
            self.setZValue(25)
        else:
            self.setPen(QPen(QColor("#38bdf8"), 1.5))
            self.setZValue(10)

    def set_highlighted(self, state: bool) -> None:
        self.is_highlighted = state
        self._apply_border()
        self.update()

    def snap_to_grid(self, gx: int, gy: int) -> None:
        self.gx = gx
        self.gy = gy
        px = gx * CELL_SIZE + (CELL_SIZE - NODE_W) / 2.0
        py = gy * CELL_SIZE + (CELL_SIZE - NODE_H) / 2.0
        self.setPos(px, py)

    def center_point(self) -> QPointF:
        return QPointF(self.pos().x() + NODE_W / 2.0, self.pos().y() + NODE_H / 2.0)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._drag_start_pos = self.pos()
            self.map_widget.roomSelected.emit(self.room.vnum)
            self.map_widget.highlight_room(self.room.vnum, center_on=False)
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        super().mouseReleaseEvent(event)
        if event.button() == Qt.LeftButton and self.pos() != self._drag_start_pos:
            cx = self.pos().x() + NODE_W / 2.0
            cy = self.pos().y() + NODE_H / 2.0
            new_gx = round((cx - CELL_SIZE / 2.0) / CELL_SIZE)
            new_gy = round((cy - CELL_SIZE / 2.0) / CELL_SIZE)
            self.map_widget.handle_node_drop(self, new_gx, new_gy)

    def contextMenuEvent(self, event) -> None:
        menu = QMenu()
        act_inspect = menu.addAction(f"Inspect Room {self.room.vnum}")
        dig_menu = menu.addMenu("Quick Dig Room")
        dig_actions = {}
        for d in ("north", "south", "east", "west", "up", "down"):
            dig_actions[dig_menu.addAction(d.capitalize())] = d
        menu.addSeparator()
        act_del = menu.addAction(f"Delete Room {self.room.vnum}")

        chosen = menu.exec(event.screenPos())
        if chosen == act_inspect:
            self.map_widget.roomSelected.emit(self.room.vnum)
        elif chosen in dig_actions:
            self.map_widget.digRequested.emit(self.room.vnum, dig_actions[chosen])
        elif chosen == act_del:
            self.map_widget.deleteRequested.emit(self.room.vnum)


class MapGraphicsView(QGraphicsView):
    def __init__(self, scene: QGraphicsScene, parent: Optional[QWidget] = None):
        super().__init__(scene, parent)
        self.setRenderHint(QPainter.Antialiasing, True)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorUnderMouse)
        self.setBackgroundBrush(QBrush(QColor("#0f172a")))
        self._zoom = 1.0

    def wheelEvent(self, event: QWheelEvent) -> None:
        delta = event.angleDelta().y()
        if delta == 0:
            event.accept()
            return
        factor = 1.15 if delta > 0 else (1.0 / 1.15)
        new_zoom = self._zoom * factor
        if 0.15 <= new_zoom <= 4.5:
            self._zoom = new_zoom
            self.scale(factor, factor)
        event.accept()

    def reset_zoom(self) -> None:
        self.resetTransform()
        self._zoom = 1.0


class AreaMapWidget(QWidget):
    roomSelected = Signal(int)
    digRequested = Signal(int, str)
    deleteRequested = Signal(int)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.area: Optional[AreaFile] = None
        self.coords: Dict[int, Tuple[int, int, int]] = {}
        self.current_floor: int = 0
        self.highlighted_vnum: Optional[int] = None
        self.node_items: Dict[int, RoomNodeItem] = {}
        self.edge_items: List[QGraphicsItem] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        toolbar = QHBoxLayout()
        toolbar.addWidget(QLabel("Z-Floor:"))
        self.floor_combo = QComboBox()
        self.floor_combo.currentIndexChanged.connect(self._on_floor_changed)
        toolbar.addWidget(self.floor_combo)

        btn_center = QPushButton("Center Selected")
        btn_center.clicked.connect(self._center_highlighted)
        toolbar.addWidget(btn_center)

        btn_zoom_reset = QPushButton("100% Zoom")
        btn_zoom_reset.clicked.connect(self._reset_zoom)
        toolbar.addWidget(btn_zoom_reset)

        btn_auto = QPushButton("Auto-Arrange")
        btn_auto.clicked.connect(self._auto_arrange)
        toolbar.addWidget(btn_auto)

        toolbar.addStretch()
        hint = QLabel("Wheel: Zoom | Drag Canvas: Pan | Drag Room: Snap | Right-Click Room: Dig/Delete")
        hint.setStyleSheet("color: #94a3b8; font-size: 11px;")
        toolbar.addWidget(hint)
        layout.addLayout(toolbar)

        self.scene = QGraphicsScene(self)
        self.view = MapGraphicsView(self.scene, self)
        layout.addWidget(self.view)

    def _area_cache_key(self) -> str:
        if not self.area:
            return "default"
        name = (self.area.name or "unnamed").strip()
        v_min = self.area.vnums[0] if self.area.vnums else 0
        return f"{name}_{v_min}"

    def _load_saved_coords(self) -> Optional[Dict[int, Tuple[int, int, int]]]:
        if not os.path.exists(LAYOUT_CACHE_FILE):
            return None
        try:
            with open(LAYOUT_CACHE_FILE, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            raw = data.get(self._area_cache_key())
            if not isinstance(raw, dict):
                return None
            parsed: Dict[int, Tuple[int, int, int]] = {}
            for k, v in raw.items():
                if isinstance(v, list) and len(v) == 3:
                    parsed[int(k)] = (int(v[0]), int(v[1]), int(v[2]))
            return parsed
        except Exception:
            return None

    def _save_coords(self) -> None:
        if not self.area or not self.coords:
            return
        data = {}
        if os.path.exists(LAYOUT_CACHE_FILE):
            try:
                with open(LAYOUT_CACHE_FILE, "r", encoding="utf-8") as fh:
                    data = json.load(fh)
            except Exception:
                data = {}
        data[self._area_cache_key()] = {
            str(vnum): [xyz[0], xyz[1], xyz[2]] for vnum, xyz in self.coords.items()
        }
        try:
            with open(LAYOUT_CACHE_FILE, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2)
        except Exception:
            pass

    def load_area(self, area: AreaFile, focus_vnum: Optional[int] = None) -> None:
        self.area = area
        if focus_vnum is not None:
            self.highlighted_vnum = focus_vnum

        saved = self._load_saved_coords()
        if saved and all(r.vnum in saved for r in area.rooms):
            self.coords = {r.vnum: saved[r.vnum] for r in area.rooms}
        else:
            self.coords = self._compute_grid_layout(area)

        floors = sorted({xyz[2] for xyz in self.coords.values()}) or [0]
        if self.highlighted_vnum in self.coords:
            self.current_floor = self.coords[self.highlighted_vnum][2]
        elif self.current_floor not in floors:
            self.current_floor = floors[0]

        self.floor_combo.blockSignals(True)
        self.floor_combo.clear()
        for fl in floors:
            self.floor_combo.addItem(f"Floor Z = {fl}", fl)
        idx = self.floor_combo.findData(self.current_floor)
        if idx >= 0:
            self.floor_combo.setCurrentIndex(idx)
        self.floor_combo.blockSignals(False)

        self._render_floor()
        if self.highlighted_vnum is not None:
            self.highlight_room(self.highlighted_vnum, center_on=True)

    def refresh_map(self, area: Optional[AreaFile] = None, focus_vnum: Optional[int] = None) -> None:
        target = area if area is not None else self.area
        if target is not None:
            self.load_area(target, focus_vnum=focus_vnum)

    def highlight_room(self, vnum: int, center_on: bool = True) -> None:
        self.highlighted_vnum = vnum
        if vnum in self.coords:
            target_floor = self.coords[vnum][2]
            if target_floor != self.current_floor:
                self.current_floor = target_floor
                idx = self.floor_combo.findData(target_floor)
                if idx >= 0:
                    self.floor_combo.blockSignals(True)
                    self.floor_combo.setCurrentIndex(idx)
                    self.floor_combo.blockSignals(False)
                self._render_floor()

        for r_vnum, item in self.node_items.items():
            item.set_highlighted(r_vnum == vnum)

        if center_on and vnum in self.node_items:
            self.view.centerOn(self.node_items[vnum])

    def _center_highlighted(self) -> None:
        if self.highlighted_vnum is not None and self.highlighted_vnum in self.node_items:
            self.view.centerOn(self.node_items[self.highlighted_vnum])

    def _reset_zoom(self) -> None:
        self.view.reset_zoom()

    def _auto_arrange(self) -> None:
        if not self.area:
            return
        self.coords = self._compute_grid_layout(self.area)
        self._save_coords()
        self._render_floor()
        if self.highlighted_vnum is not None:
            self.highlight_room(self.highlighted_vnum, center_on=True)

    def _on_floor_changed(self, idx: int) -> None:
        fl = self.floor_combo.itemData(idx)
        if fl is not None:
            self.current_floor = int(fl)
            self._render_floor()

    def _compute_grid_layout(self, area: AreaFile) -> Dict[int, Tuple[int, int, int]]:
        rooms_by_vnum = {r.vnum: r for r in area.rooms}
        placed: Dict[int, Tuple[int, int, int]] = {}
        occupied: Set[Tuple[int, int, int]] = set()
        component_offset_x = 0

        for start_room in sorted(area.rooms, key=lambda r: r.vnum):
            if start_room.vnum in placed:
                continue

            comp_placed: Dict[int, Tuple[int, int, int]] = {
                start_room.vnum: (component_offset_x, 0, 0)
            }
            occupied.add((component_offset_x, 0, 0))
            queue: deque[int] = deque([start_room.vnum])

            while queue:
                curr_vnum = queue.popleft()
                curr_room = rooms_by_vnum.get(curr_vnum)
                if not curr_room:
                    continue
                cx, cy, cz = comp_placed[curr_vnum]

                for ex in curr_room.exits:
                    dest_vnum = ex.to_room
                    if dest_vnum not in rooms_by_vnum or dest_vnum in comp_placed or dest_vnum in placed:
                        continue
                    d_name = (ex.direction or "").strip().lower()
                    dx, dy, dz = DIR_DELTAS.get(d_name, (1, 0, 0))
                    nx, ny, nz = cx + dx, cy + dy, cz + dz

                    if (nx, ny, nz) in occupied:
                        if dx != 0:
                            shift = 1 if dx > 0 else -1
                            for k, (px, py, pz) in list(comp_placed.items()):
                                if pz == nz and ((shift > 0 and px >= nx) or (shift < 0 and px <= nx)):
                                    occupied.discard((px, py, pz))
                                    comp_placed[k] = (px + shift, py, pz)
                            for v in comp_placed.values():
                                occupied.add(v)
                        elif dy != 0:
                            shift = 1 if dy > 0 else -1
                            for k, (px, py, pz) in list(comp_placed.items()):
                                if pz == nz and ((shift > 0 and py >= ny) or (shift < 0 and py <= ny)):
                                    occupied.discard((px, py, pz))
                                    comp_placed[k] = (px, py + shift, pz)
                            for v in comp_placed.values():
                                occupied.add(v)
                        else:
                            while (nx, ny, nz) in occupied:
                                nx += 1

                    comp_placed[dest_vnum] = (nx, ny, nz)
                    occupied.add((nx, ny, nz))
                    queue.append(dest_vnum)

            placed.update(comp_placed)
            max_x = max(xyz[0] for xyz in comp_placed.values())
            component_offset_x = max_x + 3

        return placed

    def _render_floor(self) -> None:
        self.scene.clear()
        self.node_items.clear()
        self.edge_items.clear()

        if not self.area:
            return

        floor_rooms = [
            r for r in self.area.rooms
            if self.coords.get(r.vnum, (0, 0, 0))[2] == self.current_floor
        ]
        if not floor_rooms:
            return

        xs = [self.coords[r.vnum][0] for r in floor_rooms]
        ys = [self.coords[r.vnum][1] for r in floor_rooms]
        min_x, max_x = min(xs) - 2, max(xs) + 3
        min_y, max_y = min(ys) - 2, max(ys) + 3

        grid_pen = QPen(QColor("#1e293b"), 1, Qt.DotLine)
        for gx in range(min_x, max_x + 1):
            x_px = gx * CELL_SIZE
            self.scene.addLine(x_px, min_y * CELL_SIZE, x_px, max_y * CELL_SIZE, grid_pen)
        for gy in range(min_y, max_y + 1):
            y_px = gy * CELL_SIZE
            self.scene.addLine(min_x * CELL_SIZE, y_px, max_x * CELL_SIZE, y_px, grid_pen)

        shop_mobs = {m.vnum for m in self.area.mobiles if getattr(m, "shop", None) or getattr(m, "repair", None)}

        for r in floor_rooms:
            gx, gy, gz = self.coords[r.vnum]
            has_mob = any((res.command or "").upper() == "M" for res in r.resets)
            has_obj = any((res.command or "").upper() == "O" for res in r.resets)
            has_shop = any(
                (res.command or "").upper() == "M" and res.arg1 in shop_mobs
                for res in r.resets
            )
            has_prog = len(r.mudprogs) > 0

            node = RoomNodeItem(
                r, gx, gy, gz, self,
                has_mob=has_mob,
                has_obj=has_obj,
                has_shop=has_shop,
                has_prog=has_prog,
            )
            if r.vnum == self.highlighted_vnum:
                node.set_highlighted(True)
            self.scene.addItem(node)
            self.node_items[r.vnum] = node

        self._redraw_edges()
        self.scene.setSceneRect(
            min_x * CELL_SIZE,
            min_y * CELL_SIZE,
            (max_x - min_x) * CELL_SIZE,
            (max_y - min_y) * CELL_SIZE,
        )

    def _redraw_edges(self) -> None:
        for item in self.edge_items:
            if item.scene() == self.scene:
                self.scene.removeItem(item)
        self.edge_items.clear()

        if not self.area:
            return

        for r_vnum, src_node in self.node_items.items():
            src_room = src_node.room
            p1 = src_node.center_point()
            for ex in src_room.exits:
                dest_vnum = ex.to_room
                if dest_vnum not in self.node_items or dest_vnum == r_vnum:
                    continue
                dst_node = self.node_items[dest_vnum]
                p2 = dst_node.center_point()

                d_name = (ex.direction or "").strip().lower()
                dx, dy, _ = DIR_DELTAS.get(d_name, (0, 0, 0))
                actual_dx = dst_node.gx - src_node.gx
                actual_dy = dst_node.gy - src_node.gy
                is_aligned = (
                    (dx == 0 and actual_dx == 0 and (dy * actual_dy) > 0)
                    or (dy == 0 and actual_dy == 0 and (dx * actual_dx) > 0)
                    or (dx != 0 and dy != 0 and (dx * actual_dx) > 0 and (dy * actual_dy) > 0)
                )

                if is_aligned:
                    pen = QPen(QColor("#64748b"), 2.0)
                else:
                    pen = QPen(QColor("#06b6d4"), 1.5, Qt.DashLine)

                line = QGraphicsLineItem(p1.x(), p1.y(), p2.x(), p2.y())
                line.setPen(pen)
                line.setZValue(2 if is_aligned else 1)
                self.scene.addItem(line)
                self.edge_items.append(line)

                has_return = any(e.to_room == r_vnum for e in dst_node.room.exits)
                if not has_return:
                    mid_x = (p1.x() + p2.x()) / 2.0
                    mid_y = (p1.y() + p2.y()) / 2.0
                    vec = QPointF(p2.x() - p1.x(), p2.y() - p1.y())
                    length = (vec.x() ** 2 + vec.y() ** 2) ** 0.5
                    if length > 1e-3:
                        ux, uy = vec.x() / length, vec.y() / length
                        px_n, py_n = -uy, ux
                        tip = QPointF(mid_x + ux * 6, mid_y + uy * 6)
                        left = QPointF(mid_x - ux * 5 + px_n * 5, mid_y - uy * 5 + py_n * 5)
                        right = QPointF(mid_x - ux * 5 - px_n * 5, mid_y - uy * 5 - py_n * 5)
                        arrow = QGraphicsPolygonItem(QPolygonF([tip, left, right]))
                        arrow.setBrush(QBrush(QColor("#f59e0b")))
                        arrow.setPen(QPen(Qt.NoPen))
                        arrow.setZValue(3)
                        self.scene.addItem(arrow)
                        self.edge_items.append(arrow)

    def handle_node_drop(self, moved_node: RoomNodeItem, new_gx: int, new_gy: int) -> None:
        old_gx, old_gy, gz = moved_node.gx, moved_node.gy, moved_node.gz
        if (new_gx, new_gy) == (old_gx, old_gy):
            moved_node.snap_to_grid(old_gx, old_gy)
            return

        occupant: Optional[RoomNodeItem] = None
        for other in self.node_items.values():
            if other is not moved_node and other.gx == new_gx and other.gy == new_gy:
                occupant = other
                break

        moved_node.snap_to_grid(new_gx, new_gy)
        self.coords[moved_node.room.vnum] = (new_gx, new_gy, gz)

        if occupant is not None:
            occupant.snap_to_grid(old_gx, old_gy)
            self.coords[occupant.room.vnum] = (old_gx, old_gy, gz)

        self._save_coords()
        self._redraw_edges()
