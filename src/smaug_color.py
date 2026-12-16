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

import html
import re
from PySide6.QtCore import QObject, QEvent, Qt
from PySide6.QtGui import QFont, QFontMetrics, QPainter, QPen, QColor, QTextCursor
from PySide6.QtWidgets import (
    QGroupBox, QVBoxLayout, QHBoxLayout, QTextEdit, QPushButton, QLabel
)
from shiboken6 import isValid

# Standard SmaugFUSS foreground (&) and background (^) ANSI color mappings
SMAUG_FG_COLORS = {
    "x": "#222222",  # Black / Dark Gray
    "r": "#aa0000",  # Dark Red
    "g": "#00aa00",  # Dark Green
    "O": "#aa5500",  # Orange / Brown
    "b": "#0000aa",  # Dark Blue
    "p": "#aa00aa",  # Purple / Magenta
    "c": "#00aaaa",  # Cyan
    "w": "#cccccc",  # Light Gray / Default White
    "z": "#666666",  # Dark Gray
    "R": "#ff5555",  # Bright Red
    "G": "#55ff55",  # Bright Green
    "Y": "#ffff55",  # Bright Yellow
    "B": "#5555ff",  # Bright Blue
    "P": "#ff55ff",  # Pink / Bright Magenta
    "C": "#55ffff",  # Bright Cyan
    "W": "#ffffff",  # Bright White
    "d": "#cccccc",  # Default / Reset Foreground
    "D": "#cccccc",  # Default / Reset Foreground
}

SMAUG_BG_COLORS = {
    "x": "transparent",
    "r": "#aa0000",
    "g": "#00aa00",
    "O": "#aa5500",
    "b": "#0000aa",
    "p": "#aa00aa",
    "c": "#00aaaa",
    "w": "#aaaaaa",
    "z": "#555555",
    "R": "#ff5555",
    "G": "#55ff55",
    "Y": "#ffff55",
    "B": "#5555ff",
    "P": "#ff55ff",
    "C": "#55ffff",
    "W": "#ffffff",
    "d": "transparent",
    "D": "transparent",
}

TARGET_LINE_WIDTH = 70


def visible_smaug_length(line: str) -> int:
    """Returns the visible character length of a line excluding & and ^ color codes."""
    count = 0
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if ch in ("&", "^") and i + 1 < n:
            nxt = line[i + 1]
            if nxt == ch:
                count += 1
                i += 2
                continue
            elif nxt == "}":
                i += 2
                continue
            else:
                i += 2
                continue
        count += 1
        i += 1
    return count


def strip_smaug_codes(text: str) -> str:
    """Strips SmaugFUSS & and ^ color codes while preserving && and ^^ literals."""
    out = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch in ("&", "^") and i + 1 < n:
            nxt = text[i + 1]
            if nxt == ch:
                out.append(ch)
                i += 2
                continue
            elif nxt == "}":
                out.append("\n")
                i += 2
                continue
            else:
                i += 2
                continue
        out.append(ch)
        i += 1
    return "".join(out)


def _wrap_single_line_ansi(line: str, width: int = TARGET_LINE_WIDTH) -> str:
    """
    Wraps a single line at `width` visible characters without flattening
    existing manual newlines. Preserves leading spaces and ANSI codes.
    """
    if not line or visible_smaug_length(line) <= width:
        return line

    leading_match = re.match(r"^(\s*)", line)
    leading = leading_match.group(1) if leading_match else ""
    body = line[len(leading):]

    tokens = re.findall(r"\S+\s*|\s+", body)
    result_lines = []
    cur = leading
    cur_vis = visible_smaug_length(leading)

    for tok in tokens:
        tok_vis = visible_smaug_length(tok)
        stripped_tok = tok.rstrip(" ")
        stripped_vis = visible_smaug_length(stripped_tok)

        if cur_vis > len(leading) and cur_vis + stripped_vis > width:
            result_lines.append(cur.rstrip(" "))
            cur = tok.lstrip(" ")
            cur_vis = visible_smaug_length(cur)
        else:
            cur += tok
            cur_vis += tok_vis

    if cur.rstrip(" ") or not result_lines:
        result_lines.append(cur.rstrip(" "))

    return "\n".join(result_lines)


def wrap_text_preserving_newlines(text: str, width: int = TARGET_LINE_WIDTH) -> str:
    """Wraps each manual line independently at `width` visible characters."""
    lines = text.split("\n")
    return "\n".join(_wrap_single_line_ansi(ln, width) for ln in lines)


def render_smaug_ansi_html(text: str) -> str:
    """Converts SmaugFUSS & and ^ color codes into styled HTML spans on a black terminal background."""
    fg = "#cccccc"
    bg = "transparent"
    out = []
    i = 0
    n = len(text)

    while i < n:
        ch = text[i]
        if ch == "&" and i + 1 < n:
            nxt = text[i + 1]
            if nxt == "&":
                out.append("&amp;")
                i += 2
                continue
            elif nxt in SMAUG_FG_COLORS:
                fg = SMAUG_FG_COLORS[nxt]
                i += 2
                continue
            elif nxt == "}":
                out.append("<br>")
                i += 2
                continue
        elif ch == "^" and i + 1 < n:
            nxt = text[i + 1]
            if nxt == "^":
                out.append("^")
                i += 2
                continue
            elif nxt in SMAUG_BG_COLORS:
                bg = SMAUG_BG_COLORS[nxt]
                i += 2
                continue

        escaped = html.escape(ch)
        if ch == "\n":
            out.append("<br>")
        else:
            out.append(f'<span style="color:{fg}; background-color:{bg};">{escaped}</span>')
        i += 1

    body = "".join(out)
    return (
        '<div style="background-color:#0d0d0d; color:#cccccc; '
        'font-family:Consolas, \'Courier New\', monospace; font-size:10.5pt; '
        f'padding:8px; white-space:pre-wrap;">{body}</div>'
    )


class _ColumnRulerFilter(QObject):
    """
    Paints a subtle vertical 70-character guide line inside a QTextEdit viewport.
    Uses return False (never super().eventFilter) to avoid Shiboken shutdown recursion.
    """
    def __init__(self, editor: QTextEdit, col: int = TARGET_LINE_WIDTH):
        super().__init__(editor)
        self.editor = editor
        self.col = col

    def eventFilter(self, obj, event):
        if not isValid(self.editor):
            return False
        try:
            vp = self.editor.viewport()
            if obj is vp and event.type() == QEvent.Paint:
                fm = QFontMetrics(self.editor.font())
                char_w = fm.horizontalAdvance("M")
                margin = self.editor.document().documentMargin()
                x_offset = self.editor.horizontalScrollBar().value()
                ruler_x = int(margin + (char_w * self.col) - x_offset + 2)

                if 0 < ruler_x < vp.width():
                    lines = self.editor.toPlainText().split("\n")
                    over_limit = any(visible_smaug_length(ln) > self.col for ln in lines)
                    painter = QPainter(vp)
                    pen_color = QColor("#d9534f") if over_limit else QColor("#556677")
                    pen_color.setAlpha(140)
                    pen = QPen(pen_color, 1, Qt.DashLine)
                    painter.setPen(pen)
                    painter.drawLine(ruler_x, 0, ruler_x, vp.height())
                    painter.end()
        except Exception:
            return False
        return False


class SmaugAnsiPreviewWidget(QGroupBox):
    """
    Live MUD terminal preview box with:
    - Quick color insertion & selection wrapping (&Rtext&d)
    - Explicit foreground (&d Off) and background (^d BG Off) reset buttons
    - 70-character visual column ruler & visible character counter
    - Line-preserving Wrap 70 and Strip Colors utilities
    """
    def __init__(self, target_editor: QTextEdit, title: str = "Live MUD ANSI Color Preview", parent=None):
        super().__init__(title, parent)
        self.target_editor = target_editor

        mono_font = QFont("Consolas", 10)
        mono_font.setStyleHint(QFont.Monospace)
        self.target_editor.setFont(mono_font)

        self._ruler_filter = _ColumnRulerFilter(self.target_editor, TARGET_LINE_WIDTH)
        self.target_editor.viewport().installEventFilter(self._ruler_filter)

        layout = QVBoxLayout(self)

        palette_row = QHBoxLayout()
        palette_row.setSpacing(3)
        for code in ["&R", "&G", "&Y", "&B", "&P", "&C", "&W", "&w", "&O", "&c", "&g", "&r"]:
            btn = QPushButton(code)
            btn.setFixedWidth(30)
            btn.setToolTip(f"Insert {code} or wrap selected text as {code}...&d")
            color_hex = SMAUG_FG_COLORS.get(code[1], "#cccccc")
            btn.setStyleSheet(
                f"background-color: #181818; color: {color_hex}; font-weight: bold; border: 1px solid #444;"
            )
            btn.clicked.connect(lambda _checked=False, c=code: self._apply_fg_code(c))
            palette_row.addWidget(btn)

        btn_fg_off = QPushButton("&d Off")
        btn_fg_off.setToolTip("Reset foreground color back to default (&d)")
        btn_fg_off.setStyleSheet("background-color: #252525; color: #e0e0e0; border: 1px solid #555; padding: 2px 6px;")
        btn_fg_off.clicked.connect(lambda: self._insert_raw_code("&d"))
        palette_row.addWidget(btn_fg_off)

        btn_bg_off = QPushButton("^d BG Off")
        btn_bg_off.setToolTip("Reset background color back to transparent (^d)")
        btn_bg_off.setStyleSheet("background-color: #252525; color: #e0e0e0; border: 1px solid #555; padding: 2px 6px;")
        btn_bg_off.clicked.connect(lambda: self._insert_raw_code("^d"))
        palette_row.addWidget(btn_bg_off)

        btn_strip = QPushButton("Strip")
        btn_strip.setToolTip("Remove all & and ^ color codes from selection (or entire box)")
        btn_strip.clicked.connect(self._strip_colors)
        palette_row.addWidget(btn_strip)

        btn_wrap = QPushButton("Wrap 70")
        btn_wrap.setToolTip("Wrap lines exceeding 70 visible chars while keeping existing manual line breaks")
        btn_wrap.clicked.connect(self._wrap_70)
        palette_row.addWidget(btn_wrap)

        palette_row.addStretch()

        self.ruler_label = QLabel("Line 1: 0 / 70 visible chars (Max: 0)")
        self.ruler_label.setStyleSheet("color: #9aa5b1; font-size: 9pt;")

        self.preview = QTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setMaximumHeight(115)
        self.preview.setStyleSheet("background-color: #0d0d0d; border: 1px solid #333;")

        layout.addLayout(palette_row)
        layout.addWidget(self.ruler_label)
        layout.addWidget(self.preview)

        self.target_editor.textChanged.connect(self.update_preview)
        self.target_editor.cursorPositionChanged.connect(self._update_ruler_stats)
        self.update_preview()

    def _apply_fg_code(self, code: str):
        cursor = self.target_editor.textCursor()
        if cursor.hasSelection():
            selected = cursor.selectedText().replace("\u2029", "\n")
            cursor.insertText(f"{code}{selected}&d")
        else:
            cursor.insertText(code)
        self.target_editor.setFocus()

    def _insert_raw_code(self, code: str):
        self.target_editor.insertPlainText(code)
        self.target_editor.setFocus()

    def _strip_colors(self):
        cursor = self.target_editor.textCursor()
        if cursor.hasSelection():
            selected = cursor.selectedText().replace("\u2029", "\n")
            cursor.insertText(strip_smaug_codes(selected))
        else:
            self.target_editor.setPlainText(strip_smaug_codes(self.target_editor.toPlainText()))
        self.target_editor.setFocus()

    def _wrap_70(self):
        cursor = self.target_editor.textCursor()
        if cursor.hasSelection():
            selected = cursor.selectedText().replace("\u2029", "\n")
            cursor.insertText(wrap_text_preserving_newlines(selected, TARGET_LINE_WIDTH))
        else:
            self.target_editor.setPlainText(
                wrap_text_preserving_newlines(self.target_editor.toPlainText(), TARGET_LINE_WIDTH)
            )
        self.target_editor.setFocus()

    def _update_ruler_stats(self):
        if not isValid(self.target_editor):
            return
        text = self.target_editor.toPlainText()
        lines = text.split("\n") if text else [""]
        max_vis = max((visible_smaug_length(ln) for ln in lines), default=0)

        cursor = self.target_editor.textCursor()
        block_num = cursor.blockNumber()
        cur_line = lines[block_num] if 0 <= block_num < len(lines) else ""
        cur_vis = visible_smaug_length(cur_line)

        color = "#ff6b6b" if max_vis > TARGET_LINE_WIDTH else "#9aa5b1"
        self.ruler_label.setStyleSheet(f"color: {color}; font-size: 9pt;")
        self.ruler_label.setText(
            f"Line {block_num + 1}: {cur_vis} / {TARGET_LINE_WIDTH} visible chars (Max: {max_vis})"
        )
        self.target_editor.viewport().update()

    def update_preview(self):
        if not isValid(self.target_editor):
            return
        self.preview.setHtml(render_smaug_ansi_html(self.target_editor.toPlainText()))
        self._update_ruler_stats()
