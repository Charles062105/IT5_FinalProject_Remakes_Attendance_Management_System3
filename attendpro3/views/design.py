"""
views/design.py
================
Centralized design tokens: colors, stylesheets, and the global QSS string.
Only the View layer should import from this module.
Part of the View layer in the MVC architecture.
"""

# ── Color palette ─────────────────────────────────────────────────────────────
PRIMARY       = "#2BBFBF"
PRIMARY_DARK  = "#1FA0A0"
PRIMARY_LIGHT = "#E8F8F8"
DANGER        = "#EF6C6C"
WARNING       = "#F5A623"
SUCCESS       = "#4CAF7D"
BG_START      = "#BFD0DC"
BG_MID        = "#D5E3EC"
BG_END        = "#C5D5E0"
SIDEBAR_BG    = "#D0DDE7"
CARD_BG       = "rgba(255,255,255,210)"
TEXT          = "#1A2B3C"
TEXT_MUTED    = "#7A9AB0"
WHITE         = "#FFFFFF"

# ── Global application stylesheet (QSS) ──────────────────────────────────────
STYLESHEET = f"""
/* ── Global ────────────────────────────────────────────────────── */
QWidget {{
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 14px;
    color: {TEXT};
    background: transparent;
}}
QMainWindow {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
        stop:0 {BG_START}, stop:0.5 {BG_MID}, stop:1 {BG_END});
}}

/* ── Sidebar ────────────────────────────────────────────────────── */
#sidebar {{
    background-color: {SIDEBAR_BG};
    border-right: 1px solid rgba(43,191,191,0.18);
}}

/* ── Buttons ────────────────────────────────────────────────────── */
QPushButton#btn-primary {{
    background: {PRIMARY};
    color: white;
    border: none;
    border-radius: 20px;
    padding: 8px 20px;
    font-weight: 600;
    font-size: 13px;
}}
QPushButton#btn-primary:hover  {{ background: {PRIMARY_DARK}; }}
QPushButton#btn-primary:pressed {{ background: #168080; }}

QPushButton#btn-danger {{
    background: {DANGER};
    color: white;
    border: none;
    border-radius: 20px;
    padding: 8px 20px;
    font-weight: 600;
    font-size: 13px;
}}
QPushButton#btn-danger:hover {{ background: #d85858; }}

QPushButton#btn-ghost {{
    background: rgba(43,191,191,0.1);
    color: {PRIMARY};
    border: none;
    border-radius: 20px;
    padding: 8px 20px;
    font-weight: 600;
    font-size: 13px;
}}
QPushButton#btn-ghost:hover {{ background: rgba(43,191,191,0.2); }}

/* ── Inputs ─────────────────────────────────────────────────────── */
QLineEdit, QComboBox, QDateEdit, QTextEdit {{
    background: rgba(255,255,255,0.7);
    border: 1.5px solid rgba(43,191,191,0.2);
    border-radius: 10px;
    padding: 9px 12px;
    font-size: 13px;
    color: {TEXT};
}}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QTextEdit:focus {{
    border-color: {PRIMARY};
}}
QComboBox::drop-down   {{ border: none; padding-right: 8px; }}
QComboBox QAbstractItemView {{
    background: white;
    border: 1px solid rgba(43,191,191,0.3);
    selection-background-color: {PRIMARY_LIGHT};
    selection-color: {TEXT};
}}

/* ── Tables ─────────────────────────────────────────────────────── */
QTableWidget {{
    background: transparent;
    border: none;
    gridline-color: rgba(0,0,0,0.04);
    font-size: 13px;
}}
QTableWidget::item {{
    padding: 10px 16px;
    border-bottom: 1px solid rgba(0,0,0,0.04);
}}
QTableWidget::item:selected {{
    background: rgba(43,191,191,0.1);
    color: {TEXT};
}}
QHeaderView::section {{
    background: transparent;
    border: none;
    border-bottom: 1px solid rgba(0,0,0,0.06);
    padding: 8px 16px;
    font-size: 12px;
    font-weight: 600;
    color: {TEXT_MUTED};
}}

/* ── Scrollbar ──────────────────────────────────────────────────── */
QScrollBar:vertical {{
    background: transparent;
    width: 6px;
}}
QScrollBar::handle:vertical {{
    background: rgba(43,191,191,0.3);
    border-radius: 3px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar:horizontal {{
    background: transparent;
    height: 6px;
}}
QScrollBar::handle:horizontal {{
    background: rgba(43,191,191,0.3);
    border-radius: 3px;
}}
"""

# ── Input field base style (reusable in dialogs / forms) ─────────────────────
INPUT_STYLE = (
    "background:#F3F7FA;"
    "border:1.5px solid rgba(43,191,191,0.2);"
    "border-radius:10px;"
    "padding:9px 12px;"
    "font-size:13px;"
)

# ── Badge color map ───────────────────────────────────────────────────────────
BADGE_COLORS: dict[str, tuple[str, str]] = {
    "present":  ("rgba(76,175,125,0.15)",  SUCCESS),
    "late":     ("rgba(245,166,35,0.15)",   WARNING),
    "absent":   ("rgba(239,108,108,0.15)",  DANGER),
    "active":   ("rgba(43,191,191,0.15)",   PRIMARY),
    "inactive": ("rgba(0,0,0,0.07)",        TEXT_MUTED),
    "pending":  ("rgba(245,166,35,0.15)",   WARNING),
    "approved": ("rgba(43,191,191,0.15)",   PRIMARY),
    "rejected": ("rgba(239,108,108,0.15)",  DANGER),
}
