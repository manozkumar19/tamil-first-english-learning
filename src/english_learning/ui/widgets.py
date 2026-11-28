"""Reusable PySide6 UI widgets including the visual microphone level indicator."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QFrame, QWidget


class MicIndicatorWidget(QWidget):
    """Visual microphone ring indicator (omits text labels per specification)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.active = False
        self.level = 0.0
        self.setFixedSize(46, 46)

    def set_state(self, active: bool, level: float = 0.0) -> None:
        self.active = active
        self.level = max(0.0, min(1.0, level))
        self.update()

    def paintEvent(self, event) -> None:  # noqa: ARG002
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cx, cy = self.width() / 2, self.height() / 2

        if self.active:
            ring_r = 12 + self.level * 9
            p.setBrush(QColor(13, 92, 92, 55))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(int(cx - ring_r), int(cy - ring_r), int(ring_r * 2), int(ring_r * 2))

        fill = QColor("#0D5C5C") if self.active else QColor("#9AA8A8")
        p.setBrush(fill)
        p.setPen(QPen(QColor("#083F3F"), 1.5))
        p.drawEllipse(int(cx - 11), int(cy - 11), 22, 22)

        # Simple microphone capsule icon
        p.setBrush(QColor("#FAF6EC"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(int(cx - 3), int(cy - 6), 6, 9, 3, 3)
        p.setPen(QPen(QColor("#FAF6EC"), 1.6))
        p.drawLine(int(cx), int(cy + 3), int(cx), int(cy + 7))
        p.drawLine(int(cx - 4), int(cy + 7), int(cx + 4), int(cy + 7))


class StyledCard(QFrame):
    """Consistent rounded card container matching the teal-and-cream theme."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("StyledCard")
        self.setFrameShape(QFrame.Shape.StyledPanel)
