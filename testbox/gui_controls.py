"""Presentation-only desktop controls. No plugin loading or task state here."""
from __future__ import annotations

import math
import time

from PySide6 import QtCore, QtGui, QtSvg, QtWidgets

from testbox.gui_theme import theme_color


# The icon is decorative. Names, categories and actions still come from the manifest.
_TOOL_ART = {
    "data.check": ("#33C98F", "#00856B", "M6 4h8M5 9h5M5 14h4M5 19h6M12 14l3 3 6-7"),
    "data.compare": ("#67B9FF", "#1960E5", "M4 8h16l-4-4M20 16H4l4 4"),
    "data.mock": ("#AF8AFF", "#7042DC", "M12 2l9 5v10l-9 5-9-5V7zM3 7l9 5 9-5M12 12v10M7.5 4.5l9 5"),
    "data.preview": ("#50CEDC", "#057FAD", "M3 11Q12-2 21 11Q12 24 3 11ZM15 11a3 3 0 1 1-6 0 3 3 0 1 1 6 0"),
    "evidence.build": ("#FF997B", "#E74262", "M3 4h18v16H3zM3 16l5-5 5 5 3-3 5 5M16 8a1 1 0 1 1-2 0 1 1 0 1 1 2 0"),
    "sql.parse": ("#FFBA56", "#E26B12", "M3 4h18v16H3zM3 9h18M3 14.5h18M9 9v11"),
    "sql.codecheck": ("#798CFF", "#4841CF", "M8 5L2 12l6 7M16 5l6 7-6 7M14 4l-4 16"),
    "sql.diff": ("#C084F9", "#9043CF", "M6 3v13M18 8v13M6 12C6 6 18 15 18 8M9 19a3 3 0 1 1-6 0 3 3 0 1 1 6 0M21 5a3 3 0 1 1-6 0 3 3 0 1 1 6 0"),
    "sql.preview": ("#41A6FD", "#1D64CC", "M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0M15 15l6 6M7 8h6M7 12h4"),
    "sql.select": ("#3EC6B4", "#008577", "M4 6l6 6-6 6M12 18h8"),
}
_GENERIC_ART = ("#8595AD", "#4D5B74", "M4 5h16v14H4zM9 5v14M13 9h3M13 13h3")


def tool_pixmap(command: str, size: int) -> QtGui.QPixmap:
    top, bottom, path = _TOOL_ART.get(command, _GENERIC_ART)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40">
      <defs><linearGradient id="t" x2="0" y2="1">
        <stop stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/>
      </linearGradient></defs>
      <rect x=".5" y=".5" width="39" height="39" rx="11" fill="url(#t)" stroke="white" stroke-opacity=".16"/>
      <path transform="translate(8 8)" d="{path}" fill="none" stroke="white" stroke-width="1.9"
            stroke-linejoin="round" stroke-linecap="round"/>
    </svg>"""
    pixmap = QtGui.QPixmap(size * 2, size * 2)
    pixmap.setDevicePixelRatio(2)
    pixmap.fill(QtCore.Qt.GlobalColor.transparent)
    renderer = QtSvg.QSvgRenderer(svg.encode())
    painter = QtGui.QPainter(pixmap)
    renderer.render(painter, QtCore.QRectF(0, 0, size, size))
    painter.end()
    return pixmap


def tool_mark(command: str, size: int) -> QtWidgets.QLabel:
    icon = QtWidgets.QLabel()
    icon.setTextFormat(QtCore.Qt.TextFormat.PlainText)
    icon.setAttribute(QtCore.Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    icon.setPixmap(tool_pixmap(command, size))
    icon.setFixedSize(size, size)
    return icon


def disclosure_button(title: str) -> QtWidgets.QPushButton:
    button = QtWidgets.QPushButton(f"▸ {title}")
    button.setObjectName("disclosure")
    button.setAccessibleName(title)
    button.setCheckable(True)
    button.toggled.connect(lambda expanded: button.setText(("▾ " if expanded else "▸ ") + title))
    return button


def motion_enabled(widget: QtWidgets.QWidget) -> bool:
    style_hints = QtWidgets.QApplication.styleHints()
    hints = style_hints.accessibility() if hasattr(style_hints, "accessibility") else None
    if hints is not None and hasattr(hints, "motionPreference"):
        return hints.motionPreference() != QtCore.Qt.MotionPreference.ReducedMotion
    return widget.style().styleHint(QtWidgets.QStyle.StyleHint.SH_Widget_Animation_Duration) > 0


class ScopeBar(QtWidgets.QTabBar):
    """A keyboard-accessible segmented selector. Only the highlight animates."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setDrawBase(False)
        self.setUsesScrollButtons(False)
        self.setMouseTracking(True)
        self.setFocusPolicy(QtCore.Qt.FocusPolicy.StrongFocus)
        self.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self._position = 0.0
        self._velocity = 0.0
        self._pressed = self._hovered = -1
        self._timer = QtCore.QTimer(self)
        self._timer.setTimerType(QtCore.Qt.TimerType.PreciseTimer)
        self._timer.setInterval(12)
        self._timer.timeout.connect(self._advance)
        self.currentChanged.connect(self._retarget)

    def tabSizeHint(self, index):
        metrics = self.fontMetrics()
        width = max((metrics.horizontalAdvance(self.tabText(i)) for i in range(self.count())), default=0)
        return QtCore.QSize(max(74, width + 28), max(34, metrics.height() + 15))

    def minimumTabSizeHint(self, index):
        return self.tabSizeHint(index)

    def _settle(self):
        self._timer.stop()
        self._position = float(self.currentIndex())
        self._velocity = 0.0
        self.update()

    def _retarget(self):
        if not self.isVisible() or not motion_enabled(self):
            self._settle()
        elif not self._timer.isActive():
            self._last_tick = time.monotonic()
            self._timer.start()

    def _advance(self):
        # Closed-form critical damping. Retargeting preserves both position and velocity.
        now = time.monotonic()
        elapsed = now - self._last_tick
        self._last_tick = now
        omega = math.tau / 0.30
        delta = self._position - self.currentIndex()
        slope = self._velocity + omega * delta
        decay = math.exp(-omega * elapsed)
        self._position = self.currentIndex() + (delta + slope * elapsed) * decay
        self._velocity = (self._velocity - omega * slope * elapsed) * decay
        if (abs(delta) < 0.001 and abs(self._velocity) < 0.01) or not motion_enabled(self):
            self._settle()
        else:
            self.update()

    def hideEvent(self, event):
        self._pressed = self._hovered = -1
        self._settle()
        super().hideEvent(event)

    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.MouseButton.LeftButton:
            self._pressed = self._hovered = self.tabAt(event.position().toPoint())
            self.update()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        self._hovered = self.tabAt(event.position().toPoint())
        self.update()

    def leaveEvent(self, event):
        self._hovered = -1
        self.update()
        super().leaveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() != QtCore.Qt.MouseButton.LeftButton:
            return super().mouseReleaseEvent(event)
        index = self.tabAt(event.position().toPoint())
        if index >= 0 and index == self._pressed:
            self.setCurrentIndex(index)
        self._pressed = -1
        self.update()

    def paintEvent(self, event):
        if not self.count():
            return
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        high = QtWidgets.QApplication.instance().property("testboxHighContrast")
        outline = theme_color("accent" if self.hasFocus() else "muted")
        painter.setPen(outline if self.hasFocus() or high else QtCore.Qt.PenStyle.NoPen)
        painter.setBrush(theme_color("raised"))
        painter.drawRoundedRect(QtCore.QRectF(self.rect()).adjusted(1, 1, -1, -1), 10, 10)
        left = max(0, min(int(self._position), self.count() - 1))
        right = min(left + 1, self.count() - 1)
        thumb = QtCore.QRectF(self.tabRect(left))
        thumb.translate((self.tabRect(right).x() - thumb.x()) * (self._position - left), 0)
        painter.setPen(theme_color("muted" if high else "border"))
        painter.setBrush(theme_color("thumb"))
        painter.drawRoundedRect(thumb.adjusted(4, 4, -4, -4), 7, 7)
        for index in range(self.count()):
            rect = self.tabRect(index)
            active = index == self.currentIndex()
            if index == self._hovered and (not active or index == self._pressed):
                painter.setPen(QtCore.Qt.PenStyle.NoPen)
                painter.setBrush(theme_color("pressed" if index == self._pressed else "hover"))
                painter.drawRoundedRect(rect.adjusted(4, 4, -4, -4), 7, 7)
            font = self.font()
            font.setWeight(QtGui.QFont.Weight.DemiBold if active else QtGui.QFont.Weight.Normal)
            painter.setFont(font)
            painter.setPen(theme_color("text" if active or index == self._hovered else "muted"))
            painter.drawText(rect, QtCore.Qt.AlignmentFlag.AlignCenter, self.tabText(index))
        painter.end()
