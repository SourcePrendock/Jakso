"""
JAKSO - Reusable Base Widgets
Professional card, button, and layout widgets.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QGraphicsDropShadowEffect, QSizePolicy, QFrame, QProgressBar
)
from PySide6.QtCore import Qt, Signal, QPropertyAnimation, QEasingCurve, Property, QSize, QTimer
from PySide6.QtGui import QColor, QPainter, QFont, QPen, QBrush, QPainterPath, QLinearGradient
from collections import deque
from app.config.constants import Colors


class Card(QFrame):
    """A styled card container with rounded corners and subtle shadow."""
    clicked = Signal()

    def __init__(self, title: str = "", parent=None, clickable: bool = False):
        super().__init__(parent)
        self.setProperty("class", "card")
        self._clickable = clickable
        if clickable:
            self.setCursor(Qt.PointingHandCursor)

        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(20, 20, 20, 20)
        self._layout.setSpacing(8)

        if title:
            self._title_label = QLabel(title)
            self._title_label.setProperty("class", "card-title")
            self._layout.addWidget(self._title_label)

        # Subtle shadow
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(20)
        shadow.setOffset(0, 2)
        shadow.setColor(QColor(0, 0, 0, 30))
        self.setGraphicsEffect(shadow)

    def mousePressEvent(self, event):
        if self._clickable and event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)

    @property
    def content_layout(self) -> QVBoxLayout:
        return self._layout


class StatCard(QFrame):
    """A statistics card showing a label, value, and optional unit."""

    def __init__(self, label: str, value: str = "—", unit: str = "",
                 icon_color: str = Colors.ACCENT, parent=None):
        super().__init__(parent)
        self.setProperty("class", "stat-card")
        self.setMinimumWidth(160)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(4)

        # Label
        self._label = QLabel(label.upper())
        self._label.setProperty("class", "stat-label")
        layout.addWidget(self._label)

        # Value row
        value_row = QHBoxLayout()
        value_row.setSpacing(4)

        self._value_label = QLabel(value)
        self._value_label.setProperty("class", "stat-value")
        value_row.addWidget(self._value_label)

        if unit:
            self._unit_label = QLabel(unit)
            self._unit_label.setProperty("class", "stat-unit")
            value_row.addWidget(self._unit_label, alignment=Qt.AlignBottom)

        value_row.addStretch()
        layout.addLayout(value_row)

        # Shadow
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(16)
        shadow.setOffset(0, 2)
        shadow.setColor(QColor(0, 0, 0, 25))
        self.setGraphicsEffect(shadow)

    def set_value(self, value: str):
        self._value_label.setText(value)

    def set_label(self, label: str):
        self._label.setText(label.upper())


class LiveSparklineWidget(QWidget):
    """
    A real-time telemetry sparkline graph.
    Renders an antialiased line chart with smooth gradient fill under the curve,
    subtle horizontal guide lines, and a glowing end point.
    """
    def __init__(self, color: str = Colors.ACCENT, max_points: int = 30, height: int = 48, parent=None):
        super().__init__(parent)
        self._color = QColor(color)
        self._max_points = max_points
        self._points = deque([0.0] * max_points, maxlen=max_points)
        self.setFixedHeight(height)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setAttribute(Qt.WA_Hover, False)

    def add_value(self, val: float):
        self._points.append(max(0.0, min(100.0, float(val))))
        self.update()

    def set_color(self, hex_color: str):
        self._color = QColor(hex_color)
        self.update()

    def paintEvent(self, event):
        w = self.width()
        h = self.height()
        if w <= 0 or h <= 0 or not self._points:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        # Draw subtle guide lines (25%, 50%, 75%)
        pen_grid = QPen(QColor(255, 255, 255, 14), 1, Qt.DashLine)
        painter.setPen(pen_grid)
        for pct in (0.25, 0.5, 0.75):
            y_grid = int(h * (1.0 - pct))
            painter.drawLine(0, y_grid, w, y_grid)

        # Calculate coordinates
        n = len(self._points)
        if n < 2:
            painter.end()
            return

        step_x = w / (n - 1)
        coords = []
        for i, val in enumerate(self._points):
            x = i * step_x
            avail_h = h - 8
            y = 4 + avail_h * (1.0 - (val / 100.0))
            coords.append((x, y))

        # Path for gradient fill
        fill_path = QPainterPath()
        fill_path.moveTo(0, h)
        fill_path.lineTo(coords[0][0], coords[0][1])
        for x, y in coords[1:]:
            fill_path.lineTo(x, y)
        fill_path.lineTo(w, h)
        fill_path.closeSubpath()

        # Gradient
        grad = QLinearGradient(0, 0, 0, h)
        top_color = QColor(self._color)
        top_color.setAlpha(70)
        bot_color = QColor(self._color)
        bot_color.setAlpha(6)
        grad.setColorAt(0.0, top_color)
        grad.setColorAt(1.0, bot_color)

        painter.fillPath(fill_path, QBrush(grad))

        # Stroke path
        stroke_path = QPainterPath()
        stroke_path.moveTo(coords[0][0], coords[0][1])
        for x, y in coords[1:]:
            stroke_path.lineTo(x, y)

        pen_line = QPen(self._color, 2.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        painter.strokePath(stroke_path, pen_line)

        # Glowing dot on the last coordinate
        last_x, last_y = coords[-1]
        halo_color = QColor(self._color)
        halo_color.setAlpha(70)
        painter.setBrush(QBrush(halo_color))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(last_x - 4.5, last_y - 4.5, 9, 9)

        painter.setBrush(QBrush(QColor(255, 255, 255)))
        painter.drawEllipse(last_x - 2.0, last_y - 2.0, 4, 4)

        painter.end()


class LiveTelemetryCard(QFrame):
    """
    Sleek futuristic telemetry card matching XTweaks Live System Stats:
    - Header: Icon + Title (e.g. CPU) + [● LIVE] green badge
    - Subtitle: Hardware model / spec (e.g. AMD Ryzen 5 5600X)
    - Big Stat: e.g. 15%
    - Live Sparkline Widget
    - Telemetry footer row: 3 columns (e.g. CORES, CLOCK, TEMP)
    """
    def __init__(self, title: str, subtitle: str = "", unit: str = "%",
                 accent_color: str = Colors.ACCENT, parent=None):
        super().__init__(parent)
        self.setProperty("class", "live-telemetry-card")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setMinimumWidth(260)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(18, 16, 18, 16)
        main_layout.setSpacing(8)

        # 1. Header row: Title + Live Badge
        header_row = QHBoxLayout()
        header_row.setSpacing(8)

        self.lbl_title = QLabel(title.upper())
        self.lbl_title.setStyleSheet("font-size: 13px; font-weight: bold; letter-spacing: 1px;")

        # [● LIVE] Badge
        live_badge = QLabel("● LIVE")
        live_badge.setStyleSheet(
            "background-color: rgba(34, 197, 94, 0.15); color: #22C55E; "
            "font-size: 10px; font-weight: bold; padding: 2px 8px; border-radius: 10px;"
        )
        header_row.addWidget(self.lbl_title)
        header_row.addWidget(live_badge)
        header_row.addStretch()
        main_layout.addLayout(header_row)

        # 2. Subtitle: Model / Hardware spec
        self.lbl_subtitle = QLabel(subtitle or "Detectando...")
        self.lbl_subtitle.setStyleSheet("color: #8E8EA8; font-size: 11px;")
        self.lbl_subtitle.setWordWrap(True)
        main_layout.addWidget(self.lbl_subtitle)

        # 3. Big Value row
        val_row = QHBoxLayout()
        val_row.setSpacing(4)
        self.lbl_value = QLabel("0")
        self.lbl_value.setStyleSheet("font-size: 28px; font-weight: 800; color: #FFFFFF;")
        self.lbl_unit = QLabel(unit)
        self.lbl_unit.setStyleSheet("font-size: 14px; font-weight: bold; color: #8E8EA8; padding-bottom: 4px;")
        val_row.addWidget(self.lbl_value, alignment=Qt.AlignBottom)
        val_row.addWidget(self.lbl_unit, alignment=Qt.AlignBottom)
        val_row.addStretch()
        main_layout.addLayout(val_row)

        # 4. Live Sparkline graph
        self.sparkline = LiveSparklineWidget(color=accent_color, height=44)
        main_layout.addWidget(self.sparkline)

        # 5. Footer telemetry row (3 metrics)
        self.footer_layout = QHBoxLayout()
        self.footer_layout.setContentsMargins(0, 4, 0, 0)
        self.footer_layout.setSpacing(12)

        self._metric_labels = {}
        main_layout.addLayout(self.footer_layout)

        # Shadow
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(18)
        shadow.setOffset(0, 3)
        shadow.setColor(QColor(0, 0, 0, 35))
        self.setGraphicsEffect(shadow)

    def set_metrics(self, col1: tuple, col2: tuple, col3: tuple):
        while self.footer_layout.count():
            item = self.footer_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                while item.layout().count():
                    sub = item.layout().takeAt(0)
                    if sub.widget():
                        sub.widget().deleteLater()

        for key, (label, val) in [("col1", col1), ("col2", col2), ("col3", col3)]:
            col_box = QVBoxLayout()
            col_box.setSpacing(1)
            lbl = QLabel(label.upper())
            lbl.setStyleSheet("font-size: 9px; font-weight: 600; color: #6B6B85; letter-spacing: 0.5px;")
            val_lbl = QLabel(str(val))
            val_lbl.setStyleSheet("font-size: 11px; font-weight: bold; color: #D1D1E0;")
            self._metric_labels[key] = val_lbl
            col_box.addWidget(lbl)
            col_box.addWidget(val_lbl)
            self.footer_layout.addLayout(col_box)

    def update_metric(self, key: str, val: str):
        if key in self._metric_labels:
            self._metric_labels[key].setText(str(val))

    def set_value(self, val_num: float, val_str: str = None):
        if val_str is None:
            val_str = f"{int(val_num)}" if float(val_num).is_integer() else f"{val_num:.1f}"
        self.lbl_value.setText(val_str)
        self.sparkline.add_value(val_num)

    def set_subtitle(self, text: str):
        self.lbl_subtitle.setText(text)



class ActionCard(QFrame):
    """A clickable action card with icon area, title, and subtitle."""
    clicked = Signal()

    def __init__(self, title: str, subtitle: str = "", parent=None):
        super().__init__(parent)
        self.setProperty("class", "action-card")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(80)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(6)

        self._title = QLabel(title)
        self._title.setProperty("class", "card-title")
        layout.addWidget(self._title)

        if subtitle:
            self._subtitle = QLabel(subtitle)
            self._subtitle.setProperty("class", "card-subtitle")
            self._subtitle.setWordWrap(True)
            layout.addWidget(self._subtitle)

        # Shadow
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(16)
        shadow.setOffset(0, 2)
        shadow.setColor(QColor(0, 0, 0, 25))
        self.setGraphicsEffect(shadow)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


class PrimaryButton(QPushButton):
    """Purple primary action button."""

    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setProperty("class", "btn-primary")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(36)


class SecondaryButton(QPushButton):
    """Subtle secondary action button."""

    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setProperty("class", "btn-secondary")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(36)


class DangerButton(QPushButton):
    """Red danger action button."""

    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setProperty("class", "btn-danger")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(36)


class SuccessButton(QPushButton):
    """Green success action button."""

    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setProperty("class", "btn-success")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(36)


class SectionHeader(QWidget):
    """A section header with title and optional subtitle."""

    def __init__(self, title: str, subtitle: str = "", parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 8)
        layout.setSpacing(2)

        self._title = QLabel(title)
        self._title.setProperty("class", "section-title")
        self._title.setWordWrap(True)
        layout.addWidget(self._title)

        if subtitle:
            self._subtitle = QLabel(subtitle)
            self._subtitle.setProperty("class", "section-subtitle")
            self._subtitle.setWordWrap(True)
            layout.addWidget(self._subtitle)


class StatusBadge(QLabel):
    """A small colored status badge."""

    def __init__(self, text: str, status: str = "info", parent=None):
        super().__init__(text, parent)
        badge_map = {
            "success": "badge-success",
            "warning": "badge-warning",
            "error": "badge-error",
            "info": "badge-info",
        }
        self.setProperty("class", badge_map.get(status, "badge-info"))
        self.setAlignment(Qt.AlignCenter)

    def set_status(self, text: str, status: str):
        self.setText(text)
        badge_map = {
            "success": "badge-success",
            "warning": "badge-warning",
            "error": "badge-error",
            "info": "badge-info",
        }
        self.setProperty("class", badge_map.get(status, "badge-info"))
        self.style().unpolish(self)
        self.style().polish(self)


class LoadingSpinner(QWidget):
    """An animated modern rotating circular spinner for async operations."""

    def __init__(self, size: int = 40, color: str = Colors.PRIMARY, line_width: int = 4, parent=None):
        super().__init__(parent)
        self._size = size
        self._color = QColor(color)
        self._line_width = line_width
        self._angle = 0
        self.setFixedSize(size, size)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._rotate)
        self._timer.setInterval(16)  # ~60 FPS

    def start(self):
        if not self._timer.isActive():
            self._timer.start()
        self.show()

    def stop(self):
        if self._timer.isActive():
            self._timer.stop()
        self.hide()

    def _rotate(self):
        self._angle = (self._angle + 6) % 360
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        rect = self.rect().adjusted(
            self._line_width, self._line_width,
            -self._line_width, -self._line_width
        )

        # Background track
        bg_color = QColor(self._color)
        bg_color.setAlpha(35)
        pen_bg = QPen(bg_color, self._line_width, Qt.SolidLine, Qt.RoundCap)
        painter.setPen(pen_bg)
        painter.drawArc(rect, 0, 360 * 16)

        # Spinning arc
        pen_arc = QPen(self._color, self._line_width, Qt.SolidLine, Qt.RoundCap)
        painter.setPen(pen_arc)
        # Draw 100-degree arc
        painter.drawArc(rect, int(-self._angle * 16), int(100 * 16))

        painter.end()


class CircularProgress(QWidget):
    """A circular progress indicator with percentage text."""

    def __init__(self, size: int = 80, line_width: int = 8, parent=None):
        super().__init__(parent)
        self._size = size
        self._line_width = line_width
        self._value = 0
        self._max_value = 100
        self._color = QColor(Colors.PRIMARY)
        self._bg_color = QColor(Colors.DARK_BORDER)
        self._text_color = QColor(Colors.DARK_TEXT)
        self.setFixedSize(size, size)

    def set_value(self, value: int):
        self._value = min(value, self._max_value)
        self.update()

    def set_colors(self, progress_color: str, bg_color: str, text_color: str):
        self._color = QColor(progress_color)
        self._bg_color = QColor(bg_color)
        self._text_color = QColor(text_color)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        rect = self.rect().adjusted(
            self._line_width, self._line_width,
            -self._line_width, -self._line_width
        )

        # Background circle
        pen = QPen(self._bg_color, self._line_width, Qt.SolidLine, Qt.RoundCap)
        painter.setPen(pen)
        painter.drawArc(rect, 0, 360 * 16)

        # Progress arc
        if self._value > 0:
            pen.setColor(self._color)
            painter.setPen(pen)
            span_angle = int(-self._value / self._max_value * 360 * 16)
            painter.drawArc(rect, 90 * 16, span_angle)

        # Text
        painter.setPen(self._text_color)
        font = QFont("Segoe UI", self._size // 5, QFont.Bold)
        painter.setFont(font)
        painter.drawText(self.rect(), Qt.AlignCenter, f"{self._value}%")

        painter.end()


class ProgressCard(Card):
    """A card with an embedded progress bar and status text."""

    def __init__(self, title: str = "Progreso", parent=None):
        super().__init__(title, parent)

        self._status_label = QLabel("Esperando...")
        self._status_label.setProperty("class", "card-subtitle")
        self._layout.addWidget(self._status_label)

        self._progress = QProgressBar()
        self._progress.setRange(0, 100)
        self._progress.setValue(0)
        self._progress.setTextVisible(False)
        self._layout.addWidget(self._progress)

        self._detail_label = QLabel("")
        self._detail_label.setProperty("class", "text-muted")
        self._detail_label.setWordWrap(True)
        self._layout.addWidget(self._detail_label)

    def set_progress(self, value: int, status: str = "", detail: str = ""):
        self._progress.setValue(value)
        if status:
            self._status_label.setText(status)
        if detail:
            self._detail_label.setText(detail)

    def reset(self):
        self._progress.setValue(0)
        self._status_label.setText("Esperando...")
        self._detail_label.setText("")


class InfoRow(QWidget):
    """A key-value row for displaying information."""

    def __init__(self, key: str, value: str = "—", parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 4)
        layout.setSpacing(12)

        self._key_label = QLabel(key)
        self._key_label.setProperty("class", "text-muted")
        self._key_label.setMinimumWidth(140)
        layout.addWidget(self._key_label)

        self._value_label = QLabel(value)
        self._value_label.setWordWrap(True)
        self._value_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(self._value_label, 1)

    def set_value(self, value: str):
        self._value_label.setText(value)

    def value(self) -> str:
        return self._value_label.text()

