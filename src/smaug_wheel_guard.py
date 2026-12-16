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

from PySide6.QtCore import QObject, QEvent, Qt
from PySide6.QtWidgets import (
    QApplication, QAbstractSpinBox, QComboBox, QAbstractSlider,
    QTreeWidget, QAbstractItemView
)


class ScrollWheelGuard(QObject):
    """
    Global event filter that:
    1. Prevents mouse wheel scrolling from accidentally modifying QSpinBox,
       QDoubleSpinBox, QComboBox, or QSlider values unless focused.
    2. Ensures QTreeWidget (Area Contents) scrolls smoothly per-pixel when
       the mouse wheel is moved anywhere over the tree or its viewport.
    """
    GUARDED_TYPES = (QAbstractSpinBox, QComboBox, QAbstractSlider)

    def __init__(self, parent=None):
        super().__init__(parent)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Wheel:
            # Find parent QTreeWidget if wheel event hit the tree or its viewport
            tree = None
            if isinstance(obj, QTreeWidget):
                tree = obj
            elif obj is not None and isinstance(obj.parent(), QTreeWidget):
                tree = obj.parent()

            if tree is not None:
                if tree.verticalScrollMode() != QAbstractItemView.ScrollPerPixel:
                    tree.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
                sb = tree.verticalScrollBar()
                if sb is not None and sb.maximum() > sb.minimum():
                    delta = event.angleDelta().y()
                    if delta == 0:
                        delta = event.pixelDelta().y()
                    if delta != 0:
                        step = max(20, sb.singleStep())
                        sb.setValue(sb.value() - int((delta / 120.0) * step * 2))
                        event.accept()
                        return True
                return False

            if isinstance(obj, self.GUARDED_TYPES):
                if not obj.hasFocus():
                    event.ignore()
                    return True

        return False


def install_scroll_wheel_guard(app: QApplication) -> ScrollWheelGuard:
    """
    Installs the wheel guard on the QApplication instance, sets StrongFocus
    on existing input controls, and cleanly removes the filter on aboutToQuit
    to prevent Shiboken atexit teardown recursion.
    """
    guard = ScrollWheelGuard(app)
    app.installEventFilter(guard)

    def _cleanup():
        try:
            app.removeEventFilter(guard)
        except Exception:
            pass

    app.aboutToQuit.connect(_cleanup)

    for widget in app.allWidgets():
        if isinstance(widget, ScrollWheelGuard.GUARDED_TYPES):
            widget.setFocusPolicy(Qt.StrongFocus)
        elif isinstance(widget, QTreeWidget):
            widget.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
            widget.verticalScrollBar().setSingleStep(20)

    return guard
