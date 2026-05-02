"""
views/widgets.py
================
Reusable UI widget factory functions shared across all View pages.
Part of the View layer in the MVC architecture.

All functions return configured PyQt6 widgets — no business logic here.
"""

from PyQt6.QtWidgets import (
    QFrame, QLabel, QVBoxLayout, QGraphicsDropShadowEffect,
    QTableWidget, QHeaderView
)
from PyQt6.QtGui import QColor
from views.design import (
    PRIMARY, TEXT, TEXT_MUTED, SUCCESS, WARNING, DANGER,
    BADGE_COLORS, CARD_BG
)


# ── Drop-shadow helper ────────────────────────────────────────────────────────
def apply_shadow(widget, blur: int = 24, offset_y: int = 4,
                 color: str = "#2B6482", alpha: int = 26) -> None:
    """Attach a drop-shadow QGraphicsEffect to any widget in-place."""
    fx = QGraphicsDropShadowEffect()
    fx.setBlurRadius(blur)
    fx.setOffset(0, offset_y)
    c = QColor(color)
    c.setAlpha(alpha)
    fx.setColor(c)
    widget.setGraphicsEffect(fx)


# ── Glassmorphism card ────────────────────────────────────────────────────────
def make_card(parent=None) -> QFrame:
    """
    Create a frosted-glass style card QFrame.
    Always add a layout to it after calling this function.
    """
    frame = QFrame(parent)
    frame.setObjectName("card")
    frame.setStyleSheet("""
        QFrame#card {
            background-color: rgba(255,255,255,210);
            border-radius: 16px;
            border: 1px solid rgba(255,255,255,160);
        }
    """)
    apply_shadow(frame)
    return frame


# ── Stat card ────────────────────────────────────────────────────────────────
def stat_card(label: str, value: str, color: str) -> QFrame:
    """
    Build a dashboard statistic card displaying a label and a large number.

    Args:
        label: Small label text shown above the number.
        value: The statistic value shown in large text.
        color: Hex color applied to the value text.
    """
    card = make_card()
    card.setMinimumHeight(110)

    lay = QVBoxLayout(card)
    lay.setContentsMargins(20, 20, 20, 20)

    lbl = QLabel(label)
    lbl.setStyleSheet(f"color:{TEXT_MUTED};font-size:12px;font-weight:500;")

    val = QLabel(value)
    val.setStyleSheet(f"color:{color};font-size:28px;font-weight:700;")

    lay.addWidget(lbl)
    lay.addWidget(val)
    lay.addStretch()
    return card


# ── Status badge pill ─────────────────────────────────────────────────────────
def badge_pill(text: str, kind: str = "pending") -> QLabel:
    """
    Return a small colored pill/badge label for status display.

    Args:
        text: The text shown on the badge (e.g. "Present").
        kind: Key into BADGE_COLORS — controls background and text color.
    """
    bg, fg = BADGE_COLORS.get(kind.lower(), BADGE_COLORS["pending"])
    lbl = QLabel(text)
    lbl.setStyleSheet(f"""
        QLabel {{
            background: {bg};
            color: {fg};
            border-radius: 12px;
            padding: 3px 10px;
            font-size: 11px;
            font-weight: 600;
        }}
    """)
    return lbl


# ── Standard table ────────────────────────────────────────────────────────────
def make_table(headers: list[str], stretch_col: int = 0) -> QTableWidget:
    """
    Create a pre-styled QTableWidget with the given column headers.

    Args:
        headers:     List of column header strings.
        stretch_col: Index of the column that should stretch to fill space.
    """
    table = QTableWidget()
    table.setColumnCount(len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.verticalHeader().setVisible(False)
    table.setShowGrid(False)
    table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
    table.horizontalHeader().setSectionResizeMode(
        stretch_col, QHeaderView.ResizeMode.Stretch
    )
    table.setAlternatingRowColors(False)
    return table


# ── Primary button style string ───────────────────────────────────────────────
def primary_btn_style(radius: int = 20) -> str:
    """Return QSS for a full primary-color button."""
    from views.design import PRIMARY, PRIMARY_DARK
    return (
        f"QPushButton{{background:{PRIMARY};color:white;border:none;"
        f"border-radius:{radius}px;padding:9px 20px;font-weight:600;font-size:13px;}}"
        f"QPushButton:hover{{background:{PRIMARY_DARK};}}"
    )


def ghost_btn_style(radius: int = 20) -> str:
    """Return QSS for a ghost (outline-style) button."""
    from views.design import PRIMARY
    return (
        f"QPushButton{{background:rgba(43,191,191,0.1);color:{PRIMARY};border:none;"
        f"border-radius:{radius}px;padding:8px 18px;font-weight:600;}}"
        f"QPushButton:hover{{background:rgba(43,191,191,0.2);}}"
    )


def danger_btn_style(radius: int = 20) -> str:
    """Return QSS for a danger/red button."""
    from views.design import DANGER
    return (
        f"QPushButton{{background:{DANGER};color:white;border:none;"
        f"border-radius:{radius}px;padding:8px 18px;font-weight:600;}}"
        f"QPushButton:hover{{background:#d85858;}}"
    )
