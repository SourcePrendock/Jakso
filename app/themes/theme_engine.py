"""
JAKSO - Theme Engine
Complete dark and light theme stylesheets with purple palette.
"""

import os
import sys
from app.config.constants import Colors, THEME_DARK, THEME_LIGHT


class ThemeEngine:
    """Generates and manages application themes."""

    @staticmethod
    def _ensure_icons_exist(icon_dir: str):
        try:
            from PySide6.QtGui import QImage, QPainter, QPainterPath, QColor, QPen, QBrush
            from PySide6.QtCore import Qt, QPointF

            check_path = os.path.join(icon_dir, "check_white.png")
            if not os.path.exists(check_path):
                img = QImage(32, 32, QImage.Format_ARGB32_Premultiplied)
                img.fill(Qt.transparent)
                p = QPainter(img)
                p.setRenderHint(QPainter.Antialiasing, True)
                pen = QPen(QColor(255, 255, 255), 3.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
                p.setPen(pen)
                path = QPainterPath()
                path.moveTo(QPointF(6.5, 16.5))
                path.lineTo(QPointF(12.5, 22.5))
                path.lineTo(QPointF(25.5, 9.0))
                p.drawPath(path)
                p.end()
                img.save(check_path, "PNG")

            radio_path = os.path.join(icon_dir, "radio_white.png")
            if not os.path.exists(radio_path):
                img_r = QImage(32, 32, QImage.Format_ARGB32_Premultiplied)
                img_r.fill(Qt.transparent)
                pr = QPainter(img_r)
                pr.setRenderHint(QPainter.Antialiasing, True)
                pr.setPen(Qt.NoPen)
                pr.setBrush(QBrush(QColor(255, 255, 255)))
                pr.drawEllipse(QPointF(16, 16), 5.5, 5.5)
                pr.end()
                img_r.save(radio_path, "PNG")
        except Exception:
            pass

    @staticmethod
    def _get_icon_url(filename: str) -> str:
        if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
            base = sys._MEIPASS
        else:
            base = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

        icon_dir = os.path.join(base, "assets", "icons")
        os.makedirs(icon_dir, exist_ok=True)
        ThemeEngine._ensure_icons_exist(icon_dir)
        icon_path = os.path.join(icon_dir, filename)
        return icon_path.replace("\\", "/")

    @staticmethod
    def get_stylesheet(theme: str) -> str:
        """Get the complete stylesheet for a theme."""
        if theme == THEME_LIGHT:
            return ThemeEngine._light_theme()
        return ThemeEngine._dark_theme()

    @staticmethod
    def _dark_theme() -> str:
        c = Colors
        check_icon = ThemeEngine._get_icon_url("check_white.png")
        radio_icon = ThemeEngine._get_icon_url("radio_white.png")
        return f"""
        /* ===== GLOBAL ===== */
        QWidget {{
            background-color: {c.DARK_BG};
            color: {c.DARK_TEXT};
            font-family: "Segoe UI", "Inter", sans-serif;
            font-size: 13px;
        }}
        QWidget:disabled {{
            color: {c.DARK_TEXT_MUTED};
        }}

        /* ===== MAIN WINDOW ===== */
        QMainWindow {{
            background-color: {c.DARK_BG};
        }}
        #centralWidget {{
            background-color: {c.DARK_BG};
        }}

        /* ===== SIDEBAR ===== */
        #sidebar {{
            background-color: {c.DARK_SIDEBAR};
            border-right: 1px solid {c.DARK_BORDER};
        }}
        #sidebarLogo {{
            padding: 20px;
        }}
        #sidebarAppName {{
            color: {c.DARK_TEXT};
            font-size: 18px;
            font-weight: bold;
        }}
        #sidebarVersion {{
            color: {c.DARK_TEXT_MUTED};
            font-size: 11px;
        }}
        .nav-button {{
            background-color: transparent;
            color: {c.DARK_TEXT_SECONDARY};
            border: none;
            border-radius: 8px;
            padding: 10px 16px;
            text-align: left;
            font-size: 13px;
            font-weight: 500;
        }}
        .nav-button:hover {{
            background-color: {c.DARK_SIDEBAR_HOVER};
            color: {c.DARK_TEXT};
        }}
        .nav-button[active="true"] {{
            background-color: {c.PRIMARY};
            color: white;
            font-weight: 600;
        }}
        .nav-separator {{
            background-color: {c.DARK_BORDER};
            max-height: 1px;
            margin: 8px 16px;
        }}

        /* ===== CONTENT AREA ===== */
        #contentArea {{
            background-color: {c.DARK_BG};
        }}
        #pageTitle {{
            color: {c.DARK_TEXT};
            font-size: 22px;
            font-weight: bold;
            padding: 0;
        }}
        #pageSubtitle {{
            color: {c.DARK_TEXT_SECONDARY};
            font-size: 13px;
        }}

        /* ===== CARDS ===== */
        .card {{
            background-color: {c.DARK_CARD};
            border: 1px solid {c.DARK_BORDER};
            border-radius: 12px;
            padding: 20px;
        }}
        .card:hover {{
            background-color: {c.DARK_CARD_HOVER};
            border-color: {c.PRIMARY};
        }}
        .card-title {{
            color: {c.DARK_TEXT};
            font-size: 15px;
            font-weight: 600;
        }}
        .card-value {{
            color: {c.DARK_TEXT};
            font-size: 28px;
            font-weight: bold;
        }}
        .card-subtitle {{
            color: {c.DARK_TEXT_SECONDARY};
            font-size: 12px;
        }}
        .card-icon {{
            color: {c.ACCENT};
        }}

        /* ===== STAT CARDS ===== */
        .stat-card {{
            background-color: {c.DARK_CARD};
            border: 1px solid {c.DARK_BORDER};
            border-radius: 12px;
            padding: 16px;
        }}
        .stat-card:hover {{
            border-color: {c.PRIMARY};
        }}
        .stat-label {{
            color: {c.DARK_TEXT_SECONDARY};
            font-size: 12px;
            font-weight: 500;
            text-transform: uppercase;
        }}
        .stat-value {{
            color: {c.DARK_TEXT};
            font-size: 32px;
            font-weight: bold;
        }}
        .stat-unit {{
            color: {c.DARK_TEXT_MUTED};
            font-size: 14px;
        }}

        /* ===== ACTION CARDS (clickable) ===== */
        .action-card {{
            background-color: {c.DARK_CARD};
            border: 1px solid {c.DARK_BORDER};
            border-radius: 12px;
            padding: 16px;
        }}
        .action-card:hover {{
            background-color: {c.DARK_CARD_HOVER};
            border-color: {c.PRIMARY};
        }}
        .action-card:pressed {{
            background-color: {c.DARK_SURFACE};
        }}

        /* ===== BUTTONS ===== */
        QPushButton {{
            background-color: {c.DARK_CARD};
            color: {c.DARK_TEXT};
            border: 1px solid {c.DARK_BORDER};
            border-radius: 8px;
            padding: 8px 20px;
            font-size: 13px;
            font-weight: 500;
            min-height: 20px;
        }}
        QPushButton:hover {{
            background-color: {c.DARK_CARD_HOVER};
            border-color: {c.PRIMARY};
        }}
        QPushButton:pressed {{
            background-color: {c.DARK_SURFACE};
        }}
        QPushButton:disabled {{
            background-color: {c.DARK_BG_SECONDARY};
            color: {c.DARK_TEXT_MUTED};
            border-color: {c.DARK_BORDER};
        }}
        .btn-primary {{
            background-color: {c.PRIMARY};
            color: white;
            border: none;
            font-weight: 600;
        }}
        .btn-primary:hover {{
            background-color: {c.PRIMARY_HOVER};
        }}
        .btn-primary:pressed {{
            background-color: {c.PRIMARY_PRESSED};
        }}
        .btn-primary:disabled {{
            background-color: {c.DARK_TEXT_MUTED};
        }}
        .btn-danger {{
            background-color: {c.ERROR};
            color: white;
            border: none;
        }}
        .btn-danger:hover {{
            background-color: #DC2626;
        }}
        .btn-success {{
            background-color: {c.SUCCESS};
            color: white;
            border: none;
        }}
        .btn-success:hover {{
            background-color: #16A34A;
        }}
        .btn-small {{
            padding: 4px 12px;
            font-size: 12px;
            min-height: 14px;
        }}

        /* ===== PROGRESS BAR ===== */
        QProgressBar {{
            background-color: {c.DARK_SURFACE};
            border: none;
            border-radius: 6px;
            min-height: 12px;
            max-height: 12px;
            text-align: center;
            color: white;
            font-size: 10px;
        }}
        QProgressBar::chunk {{
            background-color: {c.PRIMARY};
            border-radius: 6px;
        }}

        /* ===== SCROLL AREA ===== */
        QScrollArea {{
            background-color: transparent;
            border: none;
        }}
        QScrollArea > QWidget > QWidget {{
            background-color: transparent;
        }}
        QScrollBar:vertical {{
            background-color: {c.DARK_BG};
            width: 8px;
            border-radius: 4px;
            margin: 0;
        }}
        QScrollBar::handle:vertical {{
            background-color: {c.DARK_BORDER};
            border-radius: 4px;
            min-height: 30px;
        }}
        QScrollBar::handle:vertical:hover {{
            background-color: {c.PRIMARY};
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            height: 0;
        }}
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
            background: none;
        }}
        QScrollBar:horizontal {{
            background-color: {c.DARK_BG};
            height: 8px;
            border-radius: 4px;
        }}
        QScrollBar::handle:horizontal {{
            background-color: {c.DARK_BORDER};
            border-radius: 4px;
            min-width: 30px;
        }}
        QScrollBar::handle:horizontal:hover {{
            background-color: {c.PRIMARY};
        }}
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
            width: 0;
        }}

        /* ===== TABLE / TREE ===== */
        QTableWidget, QTreeWidget {{
            background-color: {c.DARK_CARD};
            border: 1px solid {c.DARK_BORDER};
            border-radius: 8px;
            gridline-color: transparent;
            selection-background-color: {c.PRIMARY};
            selection-color: white;
            alternate-background-color: {c.DARK_SURFACE};
            outline: none;
        }}
        QTableWidget::item, QTreeWidget::item {{
            padding: 8px 12px;
            border: none;
            border-bottom: 1px solid rgba(53, 53, 90, 0.35);
        }}
        QTableWidget::item:selected, QTreeWidget::item:selected {{
            background-color: {c.PRIMARY};
            color: #FFFFFF;
        }}
        QTableWidget::item:hover:!selected, QTreeWidget::item:hover:!selected {{
            background-color: {c.DARK_CARD_HOVER};
        }}
        QHeaderView::section {{
            background-color: {c.DARK_SURFACE};
            color: {c.DARK_TEXT_SECONDARY};
            border: none;
            border-bottom: 1px solid {c.DARK_BORDER};
            padding: 10px 12px;
            font-weight: 600;
            font-size: 12px;
        }}

        /* ===== LINE EDIT ===== */
        QLineEdit {{
            background-color: {c.DARK_SURFACE};
            color: {c.DARK_TEXT};
            border: 1px solid {c.DARK_BORDER};
            border-radius: 8px;
            padding: 8px 12px;
            font-size: 13px;
            selection-background-color: {c.PRIMARY};
        }}
        QLineEdit:focus {{
            border-color: {c.PRIMARY};
        }}
        QLineEdit::placeholder {{
            color: {c.DARK_TEXT_MUTED};
        }}

        /* ===== COMBO BOX ===== */
        QComboBox {{
            background-color: {c.DARK_SURFACE};
            color: {c.DARK_TEXT};
            border: 1px solid {c.DARK_BORDER};
            border-radius: 8px;
            padding: 8px 12px;
            min-height: 20px;
        }}
        QComboBox:hover {{
            border-color: {c.PRIMARY};
        }}
        QComboBox::drop-down {{
            border: none;
            width: 30px;
        }}
        QComboBox QAbstractItemView {{
            background-color: {c.DARK_CARD};
            border: 1px solid {c.DARK_BORDER};
            border-radius: 8px;
            selection-background-color: {c.PRIMARY};
            color: {c.DARK_TEXT};
        }}

        /* ===== CHECK BOX & RADIO BUTTON ===== */
        QCheckBox, QRadioButton {{
            color: {c.DARK_TEXT};
            background-color: transparent;
            spacing: 8px;
        }}
        QCheckBox::indicator, QRadioButton::indicator {{
            width: 18px;
            height: 18px;
            border: 2px solid {c.DARK_BORDER};
            border-radius: 4px;
            background-color: {c.DARK_SURFACE};
        }}
        QRadioButton::indicator {{
            border-radius: 9px;
        }}
        QCheckBox::indicator:hover, QRadioButton::indicator:hover {{
            border-color: {c.PRIMARY};
        }}
        QCheckBox::indicator:checked {{
            background-color: {c.PRIMARY};
            border-color: {c.PRIMARY};
            image: url({check_icon});
        }}
        QCheckBox::indicator:checked:hover {{
            background-color: {c.PRIMARY_HOVER};
            border-color: {c.PRIMARY_HOVER};
            image: url({check_icon});
        }}
        QRadioButton::indicator:checked {{
            background-color: {c.PRIMARY};
            border-color: {c.PRIMARY};
            image: url({radio_icon});
        }}
        QRadioButton::indicator:checked:hover {{
            background-color: {c.PRIMARY_HOVER};
            border-color: {c.PRIMARY_HOVER};
            image: url({radio_icon});
        }}

        /* ===== TOGGLE SWITCH ===== */
        .toggle-switch {{
            min-width: 44px;
            max-width: 44px;
            min-height: 24px;
            max-height: 24px;
        }}

        /* ===== LABELS ===== */
        QLabel {{
            background-color: transparent;
            border: none;
        }}
        .section-title {{
            color: {c.DARK_TEXT};
            font-size: 16px;
            font-weight: 600;
        }}
        .section-subtitle {{
            color: {c.DARK_TEXT_SECONDARY};
            font-size: 12px;
        }}
        .text-muted {{
            color: {c.DARK_TEXT_MUTED};
        }}
        .text-primary {{
            color: {c.PRIMARY};
        }}
        .text-success {{
            color: {c.SUCCESS};
        }}
        .text-warning {{
            color: {c.WARNING};
        }}
        .text-error {{
            color: {c.ERROR};
        }}
        .text-info {{
            color: {c.INFO};
        }}

        /* ===== STATUS BADGES ===== */
        .badge-success {{
            background-color: rgba(34, 197, 94, 0.15);
            color: {c.SUCCESS};
            border-radius: 10px;
            padding: 3px 10px;
            font-size: 11px;
            font-weight: 600;
        }}
        .badge-warning {{
            background-color: rgba(245, 158, 11, 0.15);
            color: {c.WARNING};
            border-radius: 10px;
            padding: 3px 10px;
            font-size: 11px;
            font-weight: 600;
        }}
        .badge-error {{
            background-color: rgba(239, 68, 68, 0.15);
            color: {c.ERROR};
            border-radius: 10px;
            padding: 3px 10px;
            font-size: 11px;
            font-weight: 600;
        }}
        .badge-info {{
            background-color: rgba(123, 47, 190, 0.2);
            color: {c.ACCENT_SOFT};
            border-radius: 10px;
            padding: 3px 10px;
            font-size: 11px;
            font-weight: 600;
        }}

        /* ===== GROUP BOX ===== */
        QGroupBox {{
            background-color: {c.DARK_CARD};
            border: 1px solid {c.DARK_BORDER};
            border-radius: 12px;
            margin-top: 16px;
            padding-top: 24px;
            font-weight: 600;
        }}
        QGroupBox::title {{
            subcontrol-origin: margin;
            subcontrol-position: top left;
            padding: 4px 12px;
            color: {c.DARK_TEXT};
        }}

        /* ===== TOOLTIP ===== */
        QToolTip {{
            background-color: {c.DARK_CARD};
            color: {c.DARK_TEXT};
            border: 1px solid {c.DARK_BORDER};
            border-radius: 6px;
            padding: 6px 10px;
            font-size: 12px;
        }}

        /* ===== MESSAGE BOX ===== */
        QMessageBox {{
            background-color: {c.DARK_BG};
        }}
        QMessageBox QLabel {{
            color: {c.DARK_TEXT};
        }}

        /* ===== DIALOG ===== */
        QDialog {{
            background-color: {c.DARK_BG};
        }}

        /* ===== TEXT EDIT ===== */
        QTextEdit, QPlainTextEdit {{
            background-color: {c.DARK_SURFACE};
            color: {c.DARK_TEXT};
            border: 1px solid {c.DARK_BORDER};
            border-radius: 8px;
            padding: 8px;
            font-family: "Cascadia Code", "Consolas", monospace;
            font-size: 12px;
        }}

        /* ===== SPLITTER ===== */
        QSplitter::handle {{
            background-color: {c.DARK_BORDER};
        }}

        /* ===== TAB WIDGET ===== */
        QTabWidget::pane {{
            background-color: {c.DARK_CARD};
            border: 1px solid {c.DARK_BORDER};
            border-radius: 8px;
        }}
        QTabBar::tab {{
            background-color: {c.DARK_SURFACE};
            color: {c.DARK_TEXT_SECONDARY};
            border: none;
            padding: 8px 16px;
            margin-right: 2px;
            border-top-left-radius: 8px;
            border-top-right-radius: 8px;
        }}
        QTabBar::tab:selected {{
            background-color: {c.PRIMARY};
            color: white;
        }}
        QTabBar::tab:hover:!selected {{
            background-color: {c.DARK_CARD_HOVER};
        }}

        /* ===== MENU ===== */
        QMenu {{
            background-color: {c.DARK_CARD};
            border: 1px solid {c.DARK_BORDER};
            border-radius: 8px;
            padding: 4px;
        }}
        QMenu::item {{
            padding: 8px 24px;
            border-radius: 4px;
        }}
        QMenu::item:selected {{
            background-color: {c.PRIMARY};
            color: white;
        }}
        """

    @staticmethod
    def _light_theme() -> str:
        c = Colors
        check_icon = ThemeEngine._get_icon_url("check_white.png")
        radio_icon = ThemeEngine._get_icon_url("radio_white.png")
        return f"""
        /* ===== GLOBAL ===== */
        QWidget {{
            background-color: {c.LIGHT_BG};
            color: {c.LIGHT_TEXT};
            font-family: "Segoe UI", "Inter", sans-serif;
            font-size: 13px;
        }}
        QWidget:disabled {{
            color: {c.LIGHT_TEXT_MUTED};
        }}

        /* ===== MAIN WINDOW ===== */
        QMainWindow {{
            background-color: {c.LIGHT_BG};
        }}
        #centralWidget {{
            background-color: {c.LIGHT_BG};
        }}

        /* ===== SIDEBAR ===== */
        #sidebar {{
            background-color: {c.LIGHT_SIDEBAR};
            border-right: 1px solid {c.LIGHT_BORDER};
        }}
        #sidebarLogo {{
            padding: 20px;
        }}
        #sidebarAppName {{
            color: {c.LIGHT_TEXT};
            font-size: 18px;
            font-weight: bold;
        }}
        #sidebarVersion {{
            color: {c.LIGHT_TEXT_MUTED};
            font-size: 11px;
        }}
        .nav-button {{
            background-color: transparent;
            color: {c.LIGHT_TEXT_SECONDARY};
            border: none;
            border-radius: 8px;
            padding: 10px 16px;
            text-align: left;
            font-size: 13px;
            font-weight: 500;
        }}
        .nav-button:hover {{
            background-color: {c.LIGHT_SIDEBAR_HOVER};
            color: {c.LIGHT_TEXT};
        }}
        .nav-button[active="true"] {{
            background-color: {c.PRIMARY};
            color: white;
            font-weight: 600;
        }}

        /* ===== CONTENT AREA ===== */
        #contentArea {{
            background-color: {c.LIGHT_BG};
        }}
        #pageTitle {{
            color: {c.LIGHT_TEXT};
            font-size: 22px;
            font-weight: bold;
        }}
        #pageSubtitle {{
            color: {c.LIGHT_TEXT_SECONDARY};
            font-size: 13px;
        }}

        /* ===== CARDS ===== */
        .card {{
            background-color: {c.LIGHT_CARD};
            border: 1px solid {c.LIGHT_BORDER};
            border-radius: 12px;
            padding: 20px;
        }}
        .card:hover {{
            background-color: {c.LIGHT_CARD_HOVER};
            border-color: {c.PRIMARY};
        }}
        .card-title {{
            color: {c.LIGHT_TEXT};
            font-size: 15px;
            font-weight: 600;
        }}
        .card-value {{
            color: {c.LIGHT_TEXT};
            font-size: 28px;
            font-weight: bold;
        }}
        .card-subtitle {{
            color: {c.LIGHT_TEXT_SECONDARY};
            font-size: 12px;
        }}

        /* ===== STAT CARDS ===== */
        .stat-card {{
            background-color: {c.LIGHT_CARD};
            border: 1px solid {c.LIGHT_BORDER};
            border-radius: 12px;
            padding: 16px;
        }}
        .stat-card:hover {{
            border-color: {c.PRIMARY};
        }}
        .stat-label {{
            color: {c.LIGHT_TEXT_SECONDARY};
            font-size: 12px;
            font-weight: 500;
            text-transform: uppercase;
        }}
        .stat-value {{
            color: {c.LIGHT_TEXT};
            font-size: 32px;
            font-weight: bold;
        }}
        .stat-unit {{
            color: {c.LIGHT_TEXT_MUTED};
            font-size: 14px;
        }}

        /* ===== ACTION CARDS ===== */
        .action-card {{
            background-color: {c.LIGHT_CARD};
            border: 1px solid {c.LIGHT_BORDER};
            border-radius: 12px;
            padding: 16px;
        }}
        .action-card:hover {{
            background-color: {c.LIGHT_CARD_HOVER};
            border-color: {c.PRIMARY};
        }}

        /* ===== BUTTONS ===== */
        QPushButton {{
            background-color: {c.LIGHT_CARD};
            color: {c.LIGHT_TEXT};
            border: 1px solid {c.LIGHT_BORDER};
            border-radius: 8px;
            padding: 8px 20px;
            font-size: 13px;
            font-weight: 500;
            min-height: 20px;
        }}
        QPushButton:hover {{
            background-color: {c.LIGHT_CARD_HOVER};
            border-color: {c.PRIMARY};
        }}
        QPushButton:pressed {{
            background-color: {c.LIGHT_BG_SECONDARY};
        }}
        QPushButton:disabled {{
            background-color: {c.LIGHT_BG_SECONDARY};
            color: {c.LIGHT_TEXT_MUTED};
        }}
        .btn-primary {{
            background-color: {c.PRIMARY};
            color: white;
            border: none;
            font-weight: 600;
        }}
        .btn-primary:hover {{
            background-color: {c.PRIMARY_HOVER};
        }}
        .btn-primary:pressed {{
            background-color: {c.PRIMARY_PRESSED};
        }}
        .btn-primary:disabled {{
            background-color: {c.LIGHT_TEXT_MUTED};
        }}
        .btn-danger {{
            background-color: {c.ERROR};
            color: white;
            border: none;
        }}
        .btn-danger:hover {{
            background-color: #DC2626;
        }}
        .btn-success {{
            background-color: {c.SUCCESS};
            color: white;
            border: none;
        }}
        .btn-success:hover {{
            background-color: #16A34A;
        }}
        .btn-small {{
            padding: 4px 12px;
            font-size: 12px;
            min-height: 14px;
        }}

        /* ===== PROGRESS BAR ===== */
        QProgressBar {{
            background-color: {c.LIGHT_BG_SECONDARY};
            border: none;
            border-radius: 6px;
            min-height: 12px;
            max-height: 12px;
            text-align: center;
            color: {c.LIGHT_TEXT};
            font-size: 10px;
        }}
        QProgressBar::chunk {{
            background-color: {c.PRIMARY};
            border-radius: 6px;
        }}

        /* ===== SCROLL AREA ===== */
        QScrollArea {{
            background-color: transparent;
            border: none;
        }}
        QScrollArea > QWidget > QWidget {{
            background-color: transparent;
        }}
        QScrollBar:vertical {{
            background-color: {c.LIGHT_BG};
            width: 8px;
            border-radius: 4px;
        }}
        QScrollBar::handle:vertical {{
            background-color: {c.LIGHT_BORDER};
            border-radius: 4px;
            min-height: 30px;
        }}
        QScrollBar::handle:vertical:hover {{
            background-color: {c.PRIMARY};
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            height: 0;
        }}
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
            background: none;
        }}
        QScrollBar:horizontal {{
            background-color: {c.LIGHT_BG};
            height: 8px;
            border-radius: 4px;
        }}
        QScrollBar::handle:horizontal {{
            background-color: {c.LIGHT_BORDER};
            border-radius: 4px;
            min-width: 30px;
        }}
        QScrollBar::handle:horizontal:hover {{
            background-color: {c.PRIMARY};
        }}
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
            width: 0;
        }}

        /* ===== TABLE / TREE ===== */
        QTableWidget, QTreeWidget {{
            background-color: {c.LIGHT_CARD};
            border: 1px solid {c.LIGHT_BORDER};
            border-radius: 8px;
            gridline-color: transparent;
            selection-background-color: {c.PRIMARY};
            selection-color: white;
            alternate-background-color: {c.LIGHT_BG};
            outline: none;
        }}
        QTableWidget::item, QTreeWidget::item {{
            padding: 8px 12px;
            border: none;
            border-bottom: 1px solid rgba(224, 220, 235, 0.5);
        }}
        QTableWidget::item:selected, QTreeWidget::item:selected {{
            background-color: {c.PRIMARY};
            color: #FFFFFF;
        }}
        QTableWidget::item:hover:!selected, QTreeWidget::item:hover:!selected {{
            background-color: {c.LIGHT_CARD_HOVER};
        }}
        QHeaderView::section {{
            background-color: {c.LIGHT_BG_SECONDARY};
            color: {c.LIGHT_TEXT_SECONDARY};
            border: none;
            border-bottom: 1px solid {c.LIGHT_BORDER};
            padding: 10px 12px;
            font-weight: 600;
            font-size: 12px;
        }}

        /* ===== LINE EDIT ===== */
        QLineEdit {{
            background-color: {c.LIGHT_CARD};
            color: {c.LIGHT_TEXT};
            border: 1px solid {c.LIGHT_BORDER};
            border-radius: 8px;
            padding: 8px 12px;
            font-size: 13px;
            selection-background-color: {c.PRIMARY};
        }}
        QLineEdit:focus {{
            border-color: {c.PRIMARY};
        }}
        QLineEdit::placeholder {{
            color: {c.LIGHT_TEXT_MUTED};
        }}

        /* ===== COMBO BOX ===== */
        QComboBox {{
            background-color: {c.LIGHT_CARD};
            color: {c.LIGHT_TEXT};
            border: 1px solid {c.LIGHT_BORDER};
            border-radius: 8px;
            padding: 8px 12px;
            min-height: 20px;
        }}
        QComboBox:hover {{
            border-color: {c.PRIMARY};
        }}
        QComboBox::drop-down {{
            border: none;
            width: 30px;
        }}
        QComboBox QAbstractItemView {{
            background-color: {c.LIGHT_CARD};
            border: 1px solid {c.LIGHT_BORDER};
            border-radius: 8px;
            selection-background-color: {c.PRIMARY};
            color: {c.LIGHT_TEXT};
        }}

        /* ===== CHECK BOX & RADIO BUTTON ===== */
        QCheckBox, QRadioButton {{
            color: {c.LIGHT_TEXT};
            background-color: transparent;
            spacing: 8px;
        }}
        QCheckBox::indicator, QRadioButton::indicator {{
            width: 18px;
            height: 18px;
            border: 2px solid {c.LIGHT_BORDER};
            border-radius: 4px;
            background-color: {c.LIGHT_CARD};
        }}
        QRadioButton::indicator {{
            border-radius: 9px;
        }}
        QCheckBox::indicator:hover, QRadioButton::indicator:hover {{
            border-color: {c.PRIMARY};
        }}
        QCheckBox::indicator:checked {{
            background-color: {c.PRIMARY};
            border-color: {c.PRIMARY};
            image: url({check_icon});
        }}
        QCheckBox::indicator:checked:hover {{
            background-color: {c.PRIMARY_HOVER};
            border-color: {c.PRIMARY_HOVER};
            image: url({check_icon});
        }}
        QRadioButton::indicator:checked {{
            background-color: {c.PRIMARY};
            border-color: {c.PRIMARY};
            image: url({radio_icon});
        }}
        QRadioButton::indicator:checked:hover {{
            background-color: {c.PRIMARY_HOVER};
            border-color: {c.PRIMARY_HOVER};
            image: url({radio_icon});
        }}

        /* ===== LABELS ===== */
        QLabel {{
            background-color: transparent;
            border: none;
        }}
        .section-title {{
            color: {c.LIGHT_TEXT};
            font-size: 16px;
            font-weight: 600;
        }}
        .section-subtitle {{
            color: {c.LIGHT_TEXT_SECONDARY};
            font-size: 12px;
        }}
        .text-muted {{
            color: {c.LIGHT_TEXT_MUTED};
        }}
        .text-primary {{
            color: {c.PRIMARY};
        }}
        .text-success {{
            color: {c.SUCCESS};
        }}
        .text-warning {{
            color: {c.WARNING};
        }}
        .text-error {{
            color: {c.ERROR};
        }}
        .text-info {{
            color: {c.INFO};
        }}

        /* ===== STATUS BADGES ===== */
        .badge-success {{
            background-color: rgba(34, 197, 94, 0.1);
            color: {c.SUCCESS};
            border-radius: 10px;
            padding: 3px 10px;
            font-size: 11px;
            font-weight: 600;
        }}
        .badge-warning {{
            background-color: rgba(245, 158, 11, 0.1);
            color: {c.WARNING};
            border-radius: 10px;
            padding: 3px 10px;
            font-size: 11px;
            font-weight: 600;
        }}
        .badge-error {{
            background-color: rgba(239, 68, 68, 0.1);
            color: {c.ERROR};
            border-radius: 10px;
            padding: 3px 10px;
            font-size: 11px;
            font-weight: 600;
        }}
        .badge-info {{
            background-color: rgba(123, 47, 190, 0.1);
            color: {c.PRIMARY};
            border-radius: 10px;
            padding: 3px 10px;
            font-size: 11px;
            font-weight: 600;
        }}

        /* ===== GROUP BOX ===== */
        QGroupBox {{
            background-color: {c.LIGHT_CARD};
            border: 1px solid {c.LIGHT_BORDER};
            border-radius: 12px;
            margin-top: 16px;
            padding-top: 24px;
            font-weight: 600;
        }}
        QGroupBox::title {{
            subcontrol-origin: margin;
            subcontrol-position: top left;
            padding: 4px 12px;
            color: {c.LIGHT_TEXT};
        }}

        /* ===== TOOLTIP ===== */
        QToolTip {{
            background-color: {c.LIGHT_CARD};
            color: {c.LIGHT_TEXT};
            border: 1px solid {c.LIGHT_BORDER};
            border-radius: 6px;
            padding: 6px 10px;
            font-size: 12px;
        }}

        /* ===== MESSAGE BOX ===== */
        QMessageBox {{
            background-color: {c.LIGHT_BG};
        }}
        QMessageBox QLabel {{
            color: {c.LIGHT_TEXT};
        }}

        /* ===== DIALOG ===== */
        QDialog {{
            background-color: {c.LIGHT_BG};
        }}

        /* ===== TEXT EDIT ===== */
        QTextEdit, QPlainTextEdit {{
            background-color: {c.LIGHT_CARD};
            color: {c.LIGHT_TEXT};
            border: 1px solid {c.LIGHT_BORDER};
            border-radius: 8px;
            padding: 8px;
            font-family: "Cascadia Code", "Consolas", monospace;
            font-size: 12px;
        }}

        /* ===== SPLITTER ===== */
        QSplitter::handle {{
            background-color: {c.LIGHT_BORDER};
        }}

        /* ===== TAB WIDGET ===== */
        QTabWidget::pane {{
            background-color: {c.LIGHT_CARD};
            border: 1px solid {c.LIGHT_BORDER};
            border-radius: 8px;
        }}
        QTabBar::tab {{
            background-color: {c.LIGHT_BG_SECONDARY};
            color: {c.LIGHT_TEXT_SECONDARY};
            border: none;
            padding: 8px 16px;
            margin-right: 2px;
            border-top-left-radius: 8px;
            border-top-right-radius: 8px;
        }}
        QTabBar::tab:selected {{
            background-color: {c.PRIMARY};
            color: white;
        }}
        QTabBar::tab:hover:!selected {{
            background-color: {c.LIGHT_CARD_HOVER};
        }}

        /* ===== MENU ===== */
        QMenu {{
            background-color: {c.LIGHT_CARD};
            border: 1px solid {c.LIGHT_BORDER};
            border-radius: 8px;
            padding: 4px;
        }}
        QMenu::item {{
            padding: 8px 24px;
            border-radius: 4px;
        }}
        QMenu::item:selected {{
            background-color: {c.PRIMARY};
            color: white;
        }}
        """

