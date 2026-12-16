import os
import io
from PySide6.QtCore import Qt, QPointF, QBuffer, QIODevice
from PySide6.QtGui import (
    QIcon, QPixmap, QPainter, QColor, QLinearGradient,
    QBrush, QPen, QPolygonF
)


def create_storm_pixmap(size: int = 256) -> QPixmap:
    """
    Renders an original, high-contrast STORM (Smaug Toolkit for Objects, Rooms, & Mobs)
    app icon: a dark slate-indigo rounded shield with a glowing gold-cyan lightning bolt
    striking through a dungeon room node grid.
    """
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)

    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)

    # 1. Background Rounded Badge (Deep Storm Indigo -> Slate)
    pad = size * 0.06
    rect_size = size - 2 * pad
    radius = size * 0.22

    bg_grad = QLinearGradient(0, pad, size, size - pad)
    bg_grad.setColorAt(0.0, QColor("#1b263b"))
    bg_grad.setColorAt(0.55, QColor("#0d1b2a"))
    bg_grad.setColorAt(1.0, QColor("#09111e"))

    p.setBrush(QBrush(bg_grad))
    p.setPen(QPen(QColor("#38bdf8"), max(2.0, size * 0.025)))
    p.drawRoundedRect(pad, pad, rect_size, rect_size, radius, radius)

    # 2. Subtle Dungeon Map Grid / Node Accent in Background
    grid_pen = QPen(QColor(56, 189, 248, 55), max(1.5, size * 0.014))
    p.setPen(grid_pen)
    c = size * 0.5
    offset = size * 0.23
    p.drawLine(QPointF(c - offset, c), QPointF(c + offset, c))
    p.drawLine(QPointF(c, c - offset), QPointF(c, c + offset))

    node_r = size * 0.055
    p.setBrush(QBrush(QColor(56, 189, 248, 80)))
    for nx, ny in [(c - offset, c), (c + offset, c), (c, c - offset), (c, c + offset)]:
        p.drawEllipse(QPointF(nx, ny), node_r, node_r)

    # 3. Stylized Storm Cloud Top Cap
    cloud_color = QColor(148, 163, 184, 70)
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(cloud_color))
    p.drawEllipse(QPointF(size * 0.36, size * 0.28), size * 0.14, size * 0.09)
    p.drawEllipse(QPointF(size * 0.52, size * 0.25), size * 0.17, size * 0.11)
    p.drawEllipse(QPointF(size * 0.66, size * 0.29), size * 0.13, size * 0.085)

    # 4. Primary Lightning Bolt (Electric Gold -> Amber)
    bolt = QPolygonF([
        QPointF(size * 0.54, size * 0.16),
        QPointF(size * 0.33, size * 0.52),
        QPointF(size * 0.49, size * 0.52),
        QPointF(size * 0.41, size * 0.84),
        QPointF(size * 0.69, size * 0.45),
        QPointF(size * 0.52, size * 0.45),
    ])

    bolt_grad = QLinearGradient(0, size * 0.16, 0, size * 0.84)
    bolt_grad.setColorAt(0.0, QColor("#fef08a"))
    bolt_grad.setColorAt(0.45, QColor("#facc15"))
    bolt_grad.setColorAt(1.0, QColor("#f59e0b"))

    p.setBrush(QBrush(bolt_grad))
    p.setPen(QPen(QColor("#ffffff"), max(1.5, size * 0.015), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPolygon(bolt)

    p.end()
    return pm


def create_storm_icon() -> QIcon:
    """Builds a multi-resolution QIcon for window titlebars and taskbars."""
    icon = QIcon()
    for sz in (16, 24, 32, 48, 64, 128, 256):
        icon.addPixmap(create_storm_pixmap(sz))
    return icon


def export_storm_ico(ico_path: str = "storm.ico") -> str:
    """Exports a multi-size Windows .ico file for STORM.exe."""
    try:
        from PIL import Image

        pil_images = []
        for sz in (16, 24, 32, 48, 64, 128, 256):
            pm = create_storm_pixmap(sz)
            buf = QBuffer()
            buf.open(QIODevice.WriteOnly)
            pm.save(buf, "PNG")
            img = Image.open(io.BytesIO(bytes(buf.data())))
            pil_images.append(img)

        pil_images[-1].save(
            ico_path,
            format="ICO",
            sizes=[(im.width, im.height) for im in pil_images],
        )
        return os.path.abspath(ico_path)
    except Exception:
        pm = create_storm_pixmap(256)
        pm.save(ico_path, "ICO")
        return os.path.abspath(ico_path)
