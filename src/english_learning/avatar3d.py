"""Customisable 3D tutor avatar renderer with lip sync, gaze, gestures, and lightweight mode."""

from __future__ import annotations

import math
from typing import Any

from PySide6.QtCore import Qt, QPointF, QTimer
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QWidget

OUTFIT_PALETTES: dict[str, tuple[str, str]] = {
    "Deep Teal": ("#0D5C5C", "#148080"),
    "Maroon": ("#7A1C32", "#A82A48"),
    "Royal Blue": ("#1D3F8A", "#3260BD"),
    "Mustard": ("#B57D14", "#DA9F2B"),
    "Emerald": ("#166B45", "#249361"),
}

OUTFIT_STYLES = ("Kurti", "Saree", "Blazer", "Casual Shirt")
HAIRSTYLES = ("Classic Bun", "Long Braid", "Shoulder Bob", "Side Part")
GLASSES_STYLES = ("None", "Round Gold", "Classic Dark", "Teal Frame")
ACCESSORY_STYLES = ("None", "Minimal Studs", "Jhumka Earrings", "Scarf")


def _project_3d(
    x: float,
    y: float,
    z: float,
    yaw: float,
    pitch: float,
    cx: float,
    cy: float,
    scale: float,
) -> tuple[float, float, float]:
    """Rotate 3D point (x, y, z) by yaw/pitch and apply perspective projection."""
    cy_cos, cy_sin = math.cos(yaw), math.sin(yaw)
    x1 = x * cy_cos + z * cy_sin
    z1 = -x * cy_sin + z * cy_cos
    cp_cos, cp_sin = math.cos(pitch), math.sin(pitch)
    y2 = y * cp_cos - z1 * cp_sin
    z2 = y * cp_sin + z1 * cp_cos
    cam_dist = 4.2
    factor = cam_dist / max(1.2, cam_dist - z2)
    return cx + x1 * scale * factor, cy + y2 * scale * factor, z2


class Avatar3DWidget(QWidget):
    """Articulated 3D tutor avatar widget supporting Normal 3D & Lightweight modes."""

    def __init__(self, config: dict[str, Any] | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.config: dict[str, Any] = dict(config or {})
        self.mouth_open: float = 0.0
        self.is_listening: bool = False
        self.is_speaking: bool = False
        self._phase: float = 0.0
        self._blink: float = 0.0
        self._tick_counter: int = 0
        self.setMinimumSize(220, 260)

        self._timer = QTimer(self)
        self._timer.setInterval(45)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start()

    def set_avatar_config(self, config: dict[str, Any]) -> None:
        self.config = dict(config)
        is_light = self.config.get("display_mode") == "lightweight"
        self._timer.setInterval(120 if is_light else 45)
        self.update()

    def set_lip_level(self, level: float) -> None:
        self.mouth_open = max(0.0, min(1.0, float(level)))
        self.is_speaking = self.mouth_open > 0.04
        self.update()

    def set_turn_state(self, speaking: bool = False, listening: bool = False) -> None:
        self.is_speaking = speaking
        self.is_listening = listening
        if not speaking:
            self.mouth_open = 0.0
        self.update()

    def _on_tick(self) -> None:
        self._tick_counter += 1
        self._phase += 0.08
        # Natural periodic eye blink
        cycle = self._tick_counter % 75
        self._blink = 1.0 if cycle in (72, 73) else 0.0
        self.update()

    def paintEvent(self, event) -> None:  # noqa: ARG002
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        lightweight = self.config.get("display_mode") == "lightweight"

        # Warm studio backdrop
        bg = QLinearGradient(0, 0, 0, h)
        bg.setColorAt(0.0, QColor("#E9F4F3"))
        bg.setColorAt(1.0, QColor("#FAF6EC"))
        painter.fillRect(0, 0, w, h, bg)

        cx = w * 0.5
        cy = h * 0.44
        scale = min(w, h) * 0.34

        # Subtle 3D head pose driven by speaking/listening state
        yaw = 0.08 * math.sin(self._phase * 0.7) if not lightweight else 0.0
        pitch = (-0.06 if self.is_listening else 0.03 * math.sin(self._phase)) if not lightweight else 0.0
        bob_y = math.sin(self._phase * 1.2) * (1.5 if not lightweight else 0.0)

        outfit = self.config.get("outfit", "Kurti")
        color_name = self.config.get("color", "Deep Teal")
        primary_hex, accent_hex = OUTFIT_PALETTES.get(color_name, OUTFIT_PALETTES["Deep Teal"])
        hairstyle = self.config.get("hairstyle", "Classic Bun")
        glasses = self.config.get("glasses", "None")
        accessory = self.config.get("accessory", "Minimal Studs")

        # 1. Back hair silhouette
        hair_color = QColor("#221C1A")
        painter.setBrush(hair_color)
        painter.setPen(Qt.PenStyle.NoPen)
        if hairstyle == "Classic Bun":
            bx, by, _ = _project_3d(0.0, -0.78, -0.35, yaw, pitch, cx, cy + bob_y, scale)
            painter.drawEllipse(QPointF(bx, by), scale * 0.34, scale * 0.32)
        elif hairstyle == "Long Braid":
            painter.drawRoundedRect(
                int(cx - scale * 0.56), int(cy - scale * 0.4), int(scale * 1.12), int(scale * 1.65), 28, 28
            )
        elif hairstyle == "Shoulder Bob":
            painter.drawRoundedRect(
                int(cx - scale * 0.62), int(cy - scale * 0.55), int(scale * 1.24), int(scale * 1.15), 34, 34
            )

        # 2. 3D Torso & Outfit shoulders
        shoulder_pts = [
            _project_3d(-0.98, 1.38, -0.1, yaw * 0.4, 0, cx, cy + bob_y, scale),
            _project_3d(-0.78, 0.72, 0.15, yaw * 0.4, 0, cx, cy + bob_y, scale),
            _project_3d(0.78, 0.72, 0.15, yaw * 0.4, 0, cx, cy + bob_y, scale),
            _project_3d(0.98, 1.38, -0.1, yaw * 0.4, 0, cx, cy + bob_y, scale),
        ]
        outfit_grad = QLinearGradient(cx - scale, cy + scale * 0.6, cx + scale, cy + scale * 1.4)
        outfit_grad.setColorAt(0.0, QColor(primary_hex))
        outfit_grad.setColorAt(1.0, QColor(accent_hex))
        painter.setBrush(outfit_grad)
        painter.setPen(QPen(QColor("#0A3B3B"), 1.2))
        painter.drawPolygon(QPolygonF([QPointF(p[0], p[1]) for p in shoulder_pts]))

        if outfit == "Saree":
            # Diagonal saree pallu drape
            p1 = _project_3d(-0.75, 0.72, 0.2, yaw * 0.4, 0, cx, cy + bob_y, scale)
            p2 = _project_3d(0.55, 1.38, 0.2, yaw * 0.4, 0, cx, cy + bob_y, scale)
            painter.setPen(QPen(QColor("#F3D27A"), 4.0))
            painter.drawLine(QPointF(p1[0], p1[1]), QPointF(p2[0], p2[1]))
        elif outfit == "Blazer":
            c1 = _project_3d(-0.22, 0.72, 0.22, yaw * 0.4, 0, cx, cy + bob_y, scale)
            c2 = _project_3d(0.0, 1.18, 0.25, yaw * 0.4, 0, cx, cy + bob_y, scale)
            c3 = _project_3d(0.22, 0.72, 0.22, yaw * 0.4, 0, cx, cy + bob_y, scale)
            painter.setBrush(QColor("#FFFFFF"))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawPolygon(QPolygonF([QPointF(c1[0], c1[1]), QPointF(c2[0], c2[1]), QPointF(c3[0], c3[1])]))

        # Scarf accessory
        if accessory == "Scarf":
            sx, sy, _ = _project_3d(0.0, 0.73, 0.25, yaw * 0.4, 0, cx, cy + bob_y, scale)
            painter.setBrush(QColor("#F5E2B8"))
            painter.setPen(QPen(QColor("#B6975B"), 1.0))
            painter.drawRoundedRect(int(sx - scale * 0.36), int(sy - 10), int(scale * 0.72), 20, 9, 9)

        # 3. Neck
        nx, ny, _ = _project_3d(0.0, 0.54, 0.05, yaw * 0.5, pitch * 0.5, cx, cy + bob_y, scale)
        painter.setBrush(QColor("#C68B59"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(int(nx - scale * 0.16), int(ny - scale * 0.15), int(scale * 0.32), int(scale * 0.38), 10, 10)

        # 4. 3D Head Facets (Shaded oval head)
        hx, hy, _ = _project_3d(0.0, 0.0, 0.15, yaw, pitch, cx, cy + bob_y, scale)
        head_grad = QLinearGradient(hx - scale * 0.5, hy - scale * 0.5, hx + scale * 0.5, hy + scale * 0.5)
        head_grad.setColorAt(0.0, QColor("#DC9F6E"))
        head_grad.setColorAt(1.0, QColor("#B97B49"))
        painter.setBrush(head_grad)
        painter.setPen(QPen(QColor("#8C5932"), 1.0))
        painter.drawEllipse(QPointF(hx, hy), scale * 0.48, scale * 0.58)

        # Earrings
        if accessory in ("Minimal Studs", "Jhumka Earrings"):
            ear_l = _project_3d(-0.49, 0.08, 0.08, yaw, pitch, cx, cy + bob_y, scale)
            ear_r = _project_3d(0.49, 0.08, 0.08, yaw, pitch, cx, cy + bob_y, scale)
            painter.setBrush(QColor("#EBC152"))
            painter.setPen(QPen(QColor("#9E7718"), 1.0))
            radius = 6.5 if accessory == "Jhumka Earrings" else 3.5
            for ex, ey, _ in (ear_l, ear_r):
                painter.drawEllipse(QPointF(ex, ey), radius, radius * (1.4 if accessory == "Jhumka Earrings" else 1.0))

        # 5. Front Hairline
        painter.setBrush(hair_color)
        painter.setPen(Qt.PenStyle.NoPen)
        hair_path = QPainterPath()
        top_l = _project_3d(-0.48, -0.18, 0.25, yaw, pitch, cx, cy + bob_y, scale)
        top_c = _project_3d(0.0, -0.64, 0.28, yaw, pitch, cx, cy + bob_y, scale)
        top_r = _project_3d(0.48, -0.18, 0.25, yaw, pitch, cx, cy + bob_y, scale)
        part_x = -0.12 if hairstyle == "Side Part" else 0.0
        part_pt = _project_3d(part_x, -0.34, 0.36, yaw, pitch, cx, cy + bob_y, scale)
        hair_path.moveTo(top_l[0], top_l[1])
        hair_path.quadTo(top_c[0], top_c[1] - scale * 0.16, top_r[0], top_r[1])
        hair_path.quadTo(part_pt[0], part_pt[1], top_l[0], top_l[1])
        painter.drawPath(hair_path)

        # 6. Eyes & Gaze
        gaze_dx = 0.03 * math.sin(self._phase * 0.5) if self.is_speaking else 0.0
        eye_l = _project_3d(-0.18, -0.06, 0.45, yaw, pitch, cx, cy + bob_y, scale)
        eye_r = _project_3d(0.18, -0.06, 0.45, yaw, pitch, cx, cy + bob_y, scale)
        eye_h = max(1.2, (1.0 - self._blink) * scale * 0.065)
        for ex, ey, _ in (eye_l, eye_r):
            painter.setBrush(QColor("#FFFFFF"))
            painter.setPen(QPen(QColor("#3B281B"), 1.0))
            painter.drawEllipse(QPointF(ex, ey), scale * 0.085, eye_h)
            if self._blink < 0.5:
                painter.setBrush(QColor("#231915"))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawEllipse(QPointF(ex + gaze_dx * scale, ey), scale * 0.04, scale * 0.04)

        # 7. Glasses
        if glasses != "None":
            frame_col = {
                "Round Gold": "#C99A2E",
                "Classic Dark": "#1F2428",
                "Teal Frame": "#0D5C5C",
            }.get(glasses, "#1F2428")
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(frame_col), 2.2))
            painter.drawEllipse(QPointF(eye_l[0], eye_l[1]), scale * 0.13, scale * 0.11)
            painter.drawEllipse(QPointF(eye_r[0], eye_r[1]), scale * 0.13, scale * 0.11)
            painter.drawLine(
                QPointF(eye_l[0] + scale * 0.13, eye_l[1]),
                QPointF(eye_r[0] - scale * 0.13, eye_r[1]),
            )

        # 8. Nose & Lip-Synced Mouth
        nose_pt = _project_3d(0.0, 0.08, 0.52, yaw, pitch, cx, cy + bob_y, scale)
        painter.setPen(QPen(QColor("#8E5830"), 1.4))
        painter.drawLine(
            QPointF(nose_pt[0], nose_pt[1] - scale * 0.04),
            QPointF(nose_pt[0] + 2, nose_pt[1] + scale * 0.04),
        )

        mouth_pt = _project_3d(0.0, 0.26, 0.46, yaw, pitch, cx, cy + bob_y, scale)
        mouth_w = scale * (0.14 + 0.04 * self.mouth_open)
        mouth_h = scale * (0.025 + 0.11 * self.mouth_open)
        painter.setBrush(QColor("#6E2424") if self.mouth_open > 0.08 else QColor("#9C4844"))
        painter.setPen(QPen(QColor("#7D3430"), 1.4))
        painter.drawEllipse(QPointF(mouth_pt[0], mouth_pt[1]), mouth_w, mouth_h)
