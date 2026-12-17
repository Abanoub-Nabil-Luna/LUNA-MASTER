"""LUNA QSS builder — one stylesheet generated from theme roles.

Covers every widget/objectName used across the desktop app so theme switching
never leaves stale colours behind. Pure string building; no Qt imports.
"""
import re

from .themes import GLASS_THEME_NAMES, build_theme
from .tokens import (FONT_FAMILY, FONT_FAMILY_MONO, FONT_FAMILY_SERIF,
                     FONT_SIZES, RADIUS, SPACING)

FONT_SCALE_MIN = 0.8
FONT_SCALE_MAX = 1.6
_FONT_SIZE_RE = re.compile(r'font-size: (\d+)px')


def clamp_font_scale(value) -> float:
    """تقييد مقياس الخط لمدى آمن حتى لا ينكسر التخطيط بأي قيمة مخزنة."""
    try:
        value = float(value)
    except (TypeError, ValueError):
        value = 1.0
    return round(max(FONT_SCALE_MIN, min(value, FONT_SCALE_MAX)), 2)


def _apply_font_scale(css: str, font_scale: float) -> str:
    """تكبير كل أحجام الخط في الـstylesheet بالنسبة نفسها (1.0 = بلا تغيير)."""
    scale = clamp_font_scale(font_scale)
    if scale == 1.0:
        return css
    return _FONT_SIZE_RE.sub(
        lambda m: f"font-size: {max(9, round(int(m.group(1)) * scale))}px", css)

_BASE_SELECTORS = (
    "QWidget", "QDialog", "QMainWindow",
)


def window_qss(name: str = 'dark', accent: str | None = None, font_scale: float = 1.0,
               direction: str | None = None) -> str:
    from .banner import banner_qss
    css = _window_qss(name, accent, direction) + "\n" + banner_qss(name, accent)
    css += "\n" + frost_pages_qss(name, accent, direction)
    if name in GLASS_THEME_NAMES:
        css += "\n" + glass_extras_qss(name, accent)
    if name == 'veio_night':
        t = build_theme(name, accent)
        side = 'right' if (direction or 'rtl') != 'ltr' else 'left'
        css += "\n" + _veio_night_qss(t, RADIUS, FONT_SIZES, side)
    if str(name).startswith('mono'):
        css = css + "\n" + mono_window_qss(name, accent)
    return _apply_font_scale(css, font_scale)


def _window_qss(name: str = 'dark', accent: str | None = None,
                direction: str | None = None) -> str:
    t = build_theme(name, accent)
    r = RADIUS
    sp = SPACING
    fs = FONT_SIZES
    side = 'right' if (direction or 'rtl') != 'ltr' else 'left'

    return f"""
# Base ------------------------------------------------------------------
QWidget, QDialog, QMainWindow {{
    background-color: {t['bg']};
    color: {t['text']};
    font-family: {FONT_FAMILY};
    font-size: {fs['body']}px;
}}
QDialog QFrame[frameShape="4"], QFrame#card {{
    background-color: {t['surface']};
    border: 1px solid {t['border']};
    border-radius: {r['lg']}px;
}}
QFrame#transparentBody {{ background: transparent; border: none; }}
QLabel {{ background: transparent; }}

# Top bar ----------------------------------------------------------------
QFrame#topbar {{
    background-color: {t['bg_elevated']};
    border-bottom: 1px solid {t['border']};
}}
QLabel#brand {{
    color: {t['text']};
    font-family: {FONT_FAMILY};
    font-size: {fs['title']}px;
    font-weight: 700;
    letter-spacing: 0.3px;
}}
QLabel#modelChip, QToolButton#modelChip {{
    background-color: {t['surface_alt']};
    color: {t['text_secondary']};
    border: 1px solid {t['border']};
    border-radius: {r['pill']}px;
    padding: 2px {sp['md']}px;
    font-family: {FONT_FAMILY_MONO};
    font-size: {fs['caption']}px;
}}
QLabel#eyebrow {{
    color: {t['muted']};
    font-family: {FONT_FAMILY};
    font-size: {fs['caption']}px;
    font-weight: 600;
    letter-spacing: 0.3px;
}}
QLabel#status {{ color: {t['muted']}; font-size: {fs['caption']}px; }}
QLabel#statusOk {{ color: {t['success']}; }}
QLabel#statusError {{ color: {t['danger']}; }}
QLabel#dashboardOnline {{ color: {t['success']}; font-weight: 600; }}

# Header central navigation (Stitch) ---------------------------------------
QFrame#headerNav {{ background: transparent; border: none; }}
QPushButton#headerNavLink {{
    background: transparent;
    border: none;
    border-radius: {r['md']}px;
    color: {t['text_secondary']};
    padding: 4px {sp['sm']}px;
    font-size: {fs['caption']}px;
}}
QPushButton#headerNavLink:hover {{ background-color: {t['hover']}; color: {t['text']}; }}
QPushButton#headerNavLink:checked {{ background-color: {t['selected']}; color: {t['accent']}; font-weight: 700; }}
QPushButton#langToggle {{
    background-color: {t['surface_alt']};
    border: 1px solid {t['border']};
    border-radius: {r['md']}px;
    color: {t['text_secondary']};
    font-family: {FONT_FAMILY_MONO};
    font-size: {fs['caption']}px;
    padding: 2px {sp['sm']}px;
}}
QPushButton#langToggle:hover {{ background-color: {t['hover']}; border-color: {t['border_strong']}; }}

# Sources margin (Stitch w-72) ---------------------------------------------
QFrame#sourcesPanel {{
    background-color: {t['surface_alt']};
    border: 1px solid {t['border']};
    border-radius: {r['lg']}px;
}}
QLabel#sourcesBody {{
    color: {t['text_secondary']};
    font-family: {FONT_FAMILY_MONO};
    font-size: {fs['caption']}px;
}}
QLabel#sourcesBody a {{ color: {t['accent']}; }}

# Semantic state badges (Stitch: Sage/Ochre/Crimson) ------------------------
QLabel#stateBadge {{
    border: 1px solid {t['border']};
    border-radius: {r['pill']}px;
    padding: 3px {sp['md']}px;
    font-family: {FONT_FAMILY_MONO};
    font-size: {fs['caption']}px;
    color: {t['text_secondary']};
    background: {t['surface']};
}}
QLabel#stateBadge[tone="success"] {{ color: {t['success']}; border-color: {t['success']}; background: {t['success_dim']}; }}
QLabel#stateBadge[tone="warn"] {{ color: {t['warn']}; border-color: {t['warn']}; background: {t['warn_dim']}; }}
QLabel#stateBadge[tone="danger"] {{ color: {t['danger']}; border-color: {t['danger']}; background: {t['danger_dim']}; }}

# Buttons ----------------------------------------------------------------
QPushButton {{
    background-color: {t['surface_alt']};
    color: {t['text']};
    border: 1px solid {t['border']};
    border-radius: {r['md']}px;
    padding: 6px {sp['lg']}px;
    font-size: {fs['body']}px;
}}
QPushButton:hover {{ background-color: {t['hover']}; border-color: {t['border_strong']}; }}
QPushButton:pressed {{ background-color: {t['selected']}; }}
QPushButton:focus {{ border-color: {t['accent']}; }}
QPushButton:disabled {{ color: {t['muted']}; border-color: {t['border']}; background-color: {t['surface']}; }}
QPushButton[role="primary"], QPushButton#send {{
    background-color: {t['accent']};
    color: {t['on_accent']};
    border: none;
    font-weight: 700;
}}
QPushButton[role="primary"]:hover, QPushButton#send:hover {{ background-color: {t['accent_strong']}; }}
QPushButton[role="primary"]:disabled {{ background-color: {t['accent_dim']}; color: {t['muted']}; }}
QPushButton[role="ghost"] {{ background: transparent; border: none; color: {t['muted']}; }}
QPushButton[role="ghost"]:hover {{ color: {t['text']}; background-color: {t['hover']}; }}
QPushButton#topIcon, QPushButton#iconBtn, QPushButton#dashboardMenuButton {{
    background: transparent;
    border: none;
    border-radius: {r['md']}px;
    color: {t['text_secondary']};
    font-size: {fs['title-sm']}px;
}}
QPushButton#topIcon:hover, QPushButton#iconBtn:hover, QPushButton#dashboardMenuButton:hover {{
    background-color: {t['hover']}; color: {t['text']};
}}
QPushButton#topIcon:checked, QPushButton#iconBtn:checked {{ background-color: {t['accent_dim']}; color: {t['accent']}; }}
QPushButton#chip {{
    background-color: {t['surface']};
    border: 1px solid {t['border']};
    border-radius: {r['md']}px;
    padding: 10px {sp['lg']}px;
    color: {t['text_secondary']};
    text-align: {side};
}}
QPushButton#chip:hover {{ border-color: {t['accent']}; color: {t['text']}; background-color: {t['surface_alt']}; }}
QPushButton#newChat, QPushButton#heroListen {{
    background-color: {t['accent_dim']};
    color: {t['accent']};
    border: 1px solid transparent;
    border-radius: {r['lg']}px;
    font-weight: 700;
}}
QPushButton#newChat:hover, QPushButton#heroListen:hover {{ border-color: {t['accent']}; }}
QPushButton#railButton {{ background: transparent; border: none; border-radius: {r['md']}px; color: {t['muted']}; padding: 8px; }}
QPushButton#railButton:hover {{ background-color: {t['hover']}; color: {t['text']}; }}
QPushButton#railButton:checked {{ background-color: {t['accent_dim']}; color: {t['accent']}; }}
QPushButton#dashboardSwitch {{ background: transparent; border: 1px solid {t['border']}; border-radius: {r['pill']}px; color: {t['text_secondary']}; padding: 4px {sp['md']}px; }}
QPushButton#dashboardSwitch:checked {{ background-color: {t['accent_dim']}; color: {t['accent']}; border-color: {t['accent']}; }}

# Inputs ------------------------------------------------------------------
QLineEdit, QTextEdit, QPlainTextEdit {{
    background-color: {t['surface']};
    color: {t['text']};
    border: 1px solid {t['border']};
    border-radius: {r['md']}px;
    padding: 6px {sp['md']}px;
    selection-background-color: {t['accent']};
    selection-color: {t['on_accent']};
}}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{ border-color: {t['accent']}; }}
QLineEdit:disabled, QTextEdit:disabled, QPlainTextEdit:disabled {{ color: {t['muted']}; background-color: {t['surface_alt']}; }}
QLineEdit[invalid="true"] {{ border-color: {t['danger']}; }}
QPlainTextEdit#composerInput {{
    background: transparent;
    border: none;
    font-size: {fs['body-lg']}px;
}}
QFrame#composer {{
    background-color: {t['surface']};
    border: 1px solid {t['border_strong']};
    border-radius: {r['xl']}px;
}}
QFrame#composer[focused="true"] {{ border-color: {t['accent']}; }}

# Combo / checkbox ---------------------------------------------------------
QComboBox {{
    background-color: {t['surface']};
    border: 1px solid {t['border']};
    border-radius: {r['md']}px;
    padding: 5px {sp['lg']}px;
    color: {t['text']};
}}
QComboBox:hover {{ border-color: {t['border_strong']}; }}
QComboBox:focus {{ border-color: {t['accent']}; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox QAbstractItemView {{
    background-color: {t['bg_elevated']};
    color: {t['text']};
    border: 1px solid {t['border_strong']};
    border-radius: {r['md']}px;
    selection-background-color: {t['selected']};
    selection-color: {t['text']};
    outline: none;
}}
QCheckBox, QRadioButton {{ spacing: {sp['sm']}px; color: {t['text_secondary']}; background: transparent; }}
QCheckBox::indicator, QRadioButton::indicator {{
    width: 17px; height: 17px;
    border: 1px solid {t['border_strong']};
    background: {t['surface']};
}}
QCheckBox::indicator {{ border-radius: 4px; }}
QRadioButton::indicator {{ border-radius: 9px; }}
QCheckBox::indicator:checked, QRadioButton::indicator:checked {{
    background-color: {t['accent']};
    border-color: {t['accent']};
}}
QCheckBox::indicator:disabled, QRadioButton::indicator:disabled {{ border-color: {t['border']}; background: {t['surface_alt']}; }}

# Menus --------------------------------------------------------------------
QMenu {{
    background-color: {t['bg_elevated']};
    color: {t['text']};
    border: 1px solid {t['border_strong']};
    border-radius: {r['lg']}px;
    padding: {sp['xs']}px;
}}
QMenu::item {{ padding: 7px {sp['xl']}px 7px {sp['lg']}px; border-radius: {r['sm']}px; }}
QMenu::item:selected {{ background-color: {t['selected']}; }}
QMenu::item:disabled {{ color: {t['muted']}; }}
QMenu::separator {{ height: 1px; background: {t['border']}; margin: {sp['xs']}px {sp['sm']}px; }}
QMenu::icon {{ padding: 0 {sp['sm']}px; }}

# Lists / sidebar ------------------------------------------------------------
QListWidget, QListView, QTreeWidget, QTableWidget {{
    background-color: {t['bg']};
    border: none;
    color: {t['text']};
    outline: none;
}}
QListWidget::item {{ border-radius: {r['md']}px; padding: 8px {sp['md']}px; margin: 1px {sp['xs']}px; color: {t['text_secondary']}; }}
QListWidget::item:hover {{ background-color: {t['hover']}; }}
QListWidget::item:selected {{ background-color: {t['selected']}; color: {t['text']}; }}
QFrame#sidebar {{ background-color: {t['bg']}; border-{side}: 1px solid {t['border']}; }}

# Scrollbars ------------------------------------------------------------------
QScrollBar:vertical {{ background: transparent; width: 9px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {t['border_strong']}; border-radius: 4px; min-height: 32px; }}
QScrollBar::handle:vertical:hover {{ background: {t['muted']}; }}
QScrollBar:horizontal {{ background: transparent; height: 9px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {t['border_strong']}; border-radius: 4px; min-width: 32px; }}
QScrollBar::handle:horizontal:hover {{ background: {t['muted']}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

# Chat ------------------------------------------------------------------------
QWidget#chatView, QTextBrowser#chatView, QTextBrowser#monitor {{ background: transparent; border: none; }}
QLabel#hint {{ color: {t['muted']}; font-size: {fs['caption']}px; }}
QLabel#typing {{ color: {t['muted']}; font-size: {fs['body-sm']}px; }}
QLabel#welcomeTitle {{ color: {t['text']}; font-family: {FONT_FAMILY}; font-size: {fs['display']}px; font-weight: 700; letter-spacing: -0.3px; }}
QLabel#welcomeSub {{ color: {t['muted']}; font-size: {fs['body-lg']}px; }}

# Workspace pages ----------------------------------------------------------------
QLabel#pageTitle {{ color: {t['text']}; font-family: {FONT_FAMILY}; font-size: {fs['title-lg']}px; font-weight: 700; letter-spacing: -0.2px; }}
QLabel#sectionTitle, QLabel#focusTitle, QLabel#dashboardWelcome {{ color: {t['text']}; font-family: {FONT_FAMILY}; font-size: {fs['title']}px; font-weight: 700; }}
QLabel#dashboardSubtitle, QLabel#workspaceSubtitle {{ color: {t['muted']}; font-size: {fs['body']}px; }}
QLabel#dashboardEyebrow {{ color: {t['muted']}; font-family: {FONT_FAMILY}; font-size: {fs['caption']}px; font-weight: 600; letter-spacing: 0.3px; }}
QLabel#dashboardBrand {{ color: {t['text']}; font-family: {FONT_FAMILY}; font-size: {fs['display']}px; font-weight: 700; letter-spacing: -0.3px; }}
QLabel#cardDescription, QLabel#workspaceCardHint, QLabel#infoText, QLabel#sideNote {{ color: {t['muted']}; font-size: {fs['body-sm']}px; }}
QLabel#cardTitle, QLabel#emptyNote {{ color: {t['text']}; font-family: {FONT_FAMILY}; font-weight: 700; }}
QLabel#focusClock {{ color: {t['accent']}; font-family: {FONT_FAMILY_MONO}; font-size: {fs['display']}px; font-weight: 500; }}
QLabel#railLogo {{ color: {t['accent']}; font-size: {fs['title-lg']}px; }}
QLabel#dashboardProvider {{ color: {t['muted']}; font-size: {fs['caption']}px; }}
QFrame#dashboardRail {{ background-color: {t['bg_elevated']}; border: 1px solid {t['border']}; border-radius: {r['xl']}px; }}
QFrame#dashboardPage {{ background: transparent; border: none; }}
QFrame#suggestionCard {{ background-color: {t['surface']}; border: 1px solid {t['border']}; border-radius: {r['lg']}px; }}
QFrame#suggestionCard:hover {{ border-color: {t['accent']}; }}

# Tool button / provider selector ---------------------------------------------------
QToolButton#providerSelector {{
    background-color: {t['surface_alt']};
    border: 1px solid {t['border']};
    border-radius: {r['pill']}px;
    color: {t['text_secondary']};
    padding: 4px {sp['md']}px;
}}
QToolButton#providerSelector:hover {{ border-color: {t['accent']}; color: {t['text']}; }}
QToolButton::menu-indicator {{ image: none; }}

# Misc --------------------------------------------------------------------------------
QToolTip {{
    background-color: {t['bg_elevated']};
    color: {t['text']};
    border: 1px solid {t['border_strong']};
    border-radius: {r['sm']}px;
    padding: 5px {sp['sm']}px;
}}
QSplitter::handle {{ background: {t['border']}; width: 1px; }}
QProgressBar {{
    background: {t['surface_alt']};
    border: none;
    border-radius: 4px;
    text-align: center;
    color: {t['text_secondary']};
}}
QProgressBar::chunk {{ background: {t['accent']}; border-radius: 4px; }}
QGroupBox {{
    border: 1px solid {t['border']};
    border-radius: {r['lg']}px;
    margin-top: {sp['lg']}px;
    color: {t['text_secondary']};
}}
QGroupBox::title {{ subcontrol-origin: margin; {side}: {sp['lg']}px; padding: 0 {sp['xs']}px; }}
""".strip() + "\n" + _frost_home_qss(t, r, fs, side)


def _frost_home_qss(t: dict, r: dict, fs: dict, side: str) -> str:
    """AYO Frost home: labeled sidebar, search field, quick cards, overview panel, composer bar.
    Every color comes from the active theme's role palette — no literal colors here."""
    acc = t['accent']
    return f"""
# Frost home — labeled navigation sidebar --------------------------------
QFrame#dashboardRail {{
    background-color: {t['bg_elevated']};
    border: 1px solid {t['border']};
    border-radius: {r['lg']}px;
}}
QLabel#railLogo {{ color: {acc}; font-size: 30px; background: transparent; }}
QLabel#railBrand {{ color: {t['text']}; font-size: 19px; font-weight: 700; background: transparent; }}
QToolButton#railButton {{
    background: transparent; color: {t['muted']};
    border: 1px solid transparent; border-radius: {r['md']}px;
    padding: 8px 12px; text-align: {side}; font-size: {fs['body']}px;
}}
QToolButton#railButton:hover {{ background: {t['hover']}; color: {t['text']}; }}
QToolButton#railButton:checked {{
    background: {t['selected']}; color: {t['accent_strong']}; font-weight: 600;
}}
QFrame#proCard {{
    background-color: {t['selected']};
    border: 1px solid {t['accent']};
    border-radius: {r['lg']}px;
}}
QLabel#proCardTitle {{ color: {t['text']}; font-weight: 700; font-size: {fs['body']}px; background: transparent; }}
QLabel#proCardValue {{ color: {t['accent_strong']}; font-size: 11px; background: transparent; }}
QPushButton#proCardAction {{
    background-color: {acc}; color: {t['on_accent']}; font-weight: 600;
    border: none; border-radius: {r['md']}px; padding: 7px 12px;
}}
QPushButton#proCardAction:hover {{ background-color: {t['accent_strong']}; }}

# Frost home — top bar additions -----------------------------------------
QLineEdit#searchField {{
    background-color: {t['surface']};
    border: 1px solid {t['border']};
    border-radius: {r['pill']}px;
    padding: 6px 14px; font-size: {fs['body']}px; color: {t['text']};
}}
QLineEdit#searchField:focus {{ border: 1px solid {acc}; }}
QPushButton#accountChip {{
    background-color: {t['selected']}; color: {t['accent_strong']};
    border: 1px solid {t['border']}; border-radius: {r['pill']}px;
    font-weight: 700; font-size: {fs['body']}px;
}}
QPushButton#windowButton {{
    background: transparent; color: {t['muted']};
    border: none; border-radius: {r['sm']}px; font-size: 14px; padding: 4px 10px;
}}
QPushButton#windowButton:hover {{ background: {t['hover']}; color: {t['text']}; }}
QPushButton#windowCloseButton:hover {{ background: {t['danger_dim']}; color: {t['danger']}; }}

# Frost home — welcome hero ----------------------------------------------
QLabel#dashboardGreeting {{ color: {t['muted']}; font-size: {fs['body']}px; background: transparent; }}
QLabel#dashboardWelcome {{ color: {t['text']}; font-weight: 700; font-size: 30px; background: transparent; }}
QLabel#dashboardSubtitle {{ color: {t['text_secondary']}; background: transparent; }}

# Frost home — quick action cards ----------------------------------------
QFrame#quickCard {{
    background-color: {t['surface']};
    border: 1px solid {t['border']};
    border-radius: {r['lg']}px;
}}
QFrame#quickCard:hover {{ border: 1px solid {acc}; background-color: {t['bg_elevated']}; }}
QLabel#quickCardIcon {{
    background-color: {t['selected']}; color: {t['accent_strong']};
    border-radius: {r['md']}px; font-size: 18px; padding: 6px 10px; min-width: 20px;
}}
QLabel#quickCardTitle {{ color: {t['text']}; font-weight: 600; background: transparent; }}
QLabel#quickCardDesc {{ color: {t['muted']}; background: transparent; }}
QLabel#quickCardArrow {{ color: {t['accent_strong']}; font-weight: 700; background: transparent; }}

# Frost home — quick overview panel --------------------------------------
QFrame#overviewPanel {{
    background-color: {t['bg_elevated']};
    border: 1px solid {t['border']};
    border-radius: {r['lg']}px;
}}
QLabel#overviewTitle {{ color: {t['text']}; font-weight: 700; background: transparent; }}
QLabel#overviewRowLabel {{ color: {t['muted']}; background: transparent; }}
QLabel#overviewRowValue {{ color: {t['text']}; font-weight: 600; background: transparent; }}
QFrame#overviewRow {{
    background-color: {t['surface']};
    border: 1px solid {t['border']};
    border-radius: {r['md']}px;
}}

# Frost home — bottom ask bar --------------------------------------------
QFrame#composerBar {{
    background-color: {t['surface']};
    border: 1px solid {t['border']};
    border-radius: {r['pill']}px;
}}
QLineEdit#askField {{
    background: transparent; border: none; color: {t['text']};
    font-size: {fs['body']}px; padding: 8px 6px;
}}
QPushButton#askIconButton {{
    background: transparent; color: {t['muted']};
    border: none; border-radius: {r['sm']}px; font-size: 15px; padding: 6px 8px;
}}
QPushButton#askIconButton:hover {{ background: {t['hover']}; color: {t['text']}; }}
QPushButton#askSendButton {{
    background-color: {acc}; color: {t['on_accent']};
    border: none; border-radius: {r['pill']}px;
    font-weight: 700; font-size: 15px;
}}
QPushButton#askSendButton:hover {{ background-color: {t['accent_strong']}; }}



# Rounded chat transcript -------------------------------------------------
QFrame#userMessageBubble {{
    background-color: {t['surface_alt']};
    border: 1px solid {t['border']};
    border-radius: {r['lg']}px;
}}
QFrame#assistantMessageBubble {{
    background-color: {t['surface']};
    border: 1px solid {t['border']};
    border-radius: {r['lg']}px;
}}
QTextBrowser#messageBody {{ background: transparent; border: none; color: {t['text']}; }}
QLabel#messageTimestamp {{ color: {t['muted']}; font-size: {fs['caption']}px; background: transparent; }}
QWidget#messageActionToolbar {{ background: transparent; border: none; }}
QToolButton#messageActionButton {{
    background-color: {t['surface_alt']};
    color: {t['text_secondary']};
    border: 1px solid {t['border']};
    border-radius: {r['sm']}px;
    min-width: 28px;
    min-height: 26px;
    padding: 2px 6px;
}}
QToolButton#messageActionButton:hover {{
    color: {t['accent_strong']};
    border-color: {t['accent']};
    background-color: {t['selected']};
}}

# Projects workspace -----------------------------------------------------
QWidget#projectsPage, QWidget#projectsGrid, QWidget#projectDetailBody {{
    background: transparent;
}}
QLabel#projectsTitle {{ color: {t['text']}; font-size: {fs['title']}px; font-weight: 700; background: transparent; }}
QLabel#projectsSubtitle, QLabel#projectUpdated, QLabel#projectFacts {{
    color: {t['muted']}; font-size: {fs['caption']}px; background: transparent;
}}
QLineEdit#projectsSearch, QLineEdit#projectDialogName,
QFrame#projectPanel QLineEdit, QFrame#projectPanel QPlainTextEdit,
QFrame#projectPanel QListWidget, QFrame#projectPanel QComboBox,
QDialog#projectDialog QLineEdit, QDialog#projectDialog QPlainTextEdit {{
    background-color: {t['surface_alt']};
    color: {t['text']};
    border: 1px solid {t['border']};
    border-radius: {r['md']}px;
    padding: 8px 11px;
    selection-background-color: {t['selected']};
}}
QLineEdit#projectsSearch:focus, QFrame#projectPanel QLineEdit:focus,
QFrame#projectPanel QPlainTextEdit:focus, QDialog#projectDialog QLineEdit:focus {{
    border-color: {t['accent']};
}}
QFrame#projectCard, QFrame#projectPanel {{
    background-color: {t['surface']};
    border: 1px solid {t['border']};
    border-radius: {r['lg']}px;
}}
QFrame#projectCard:hover {{
    background-color: {t['bg_elevated']};
    border-color: {t['accent']};
}}
QLabel#projectBadge {{
    color: {t['accent_strong']};
    background-color: {t['selected']};
    border: 1px solid {t['border']};
    border-radius: {r['md']}px;
    font-size: {fs['title']}px;
    font-weight: 700;
}}
QLabel#projectTitle {{ color: {t['text']}; font-weight: 700; background: transparent; }}
QLabel#projectDescription {{ color: {t['text_secondary']}; background: transparent; }}
QLabel#projectTags {{ color: {t['accent_strong']}; font-size: {fs['caption']}px; background: transparent; }}
QLabel#projectStatus {{
    color: {t['text_secondary']}; background: {t['surface_alt']};
    border: 1px solid {t['border']}; border-radius: {r['pill']}px;
    padding: 3px 8px; font-size: {fs['caption']}px;
}}
QLabel#projectStatus[status="active"] {{ color: {t['success']}; }}
QLabel#projectStatus[status="paused"] {{ color: {t['warn']}; }}
QLabel#projectStatus[status="archived"] {{ color: {t['muted']}; }}
QLabel#projectPanelTitle {{ color: {t['text']}; font-weight: 700; background: transparent; }}
QLabel#projectsEmpty, QLabel#projectError {{ color: {t['muted']}; background: transparent; padding: 18px; }}
QPushButton#projectsNew {{
    color: {t['on_accent']}; background-color: {t['accent']};
    border: 1px solid {t['accent']}; border-radius: {r['md']}px;
    padding: 8px 13px; font-weight: 700;
}}
QPushButton#projectsNew:hover {{ background-color: {t['accent_strong']}; border-color: {t['accent_strong']}; }}
QPushButton#projectsBack, QPushButton#projectsChip {{
    color: {t['text_secondary']}; background-color: {t['surface_alt']};
    border: 1px solid {t['border']}; border-radius: {r['md']}px; padding: 7px 11px;
}}
QPushButton#projectsBack:hover, QPushButton#projectsChip:hover {{
    color: {t['text']}; border-color: {t['accent']}; background-color: {t['hover']};
}}
QPushButton#projectsChip:checked {{
    color: {t['accent_strong']}; border-color: {t['accent']}; background-color: {t['selected']};
}}
QPushButton#projectsDanger {{
    color: {t['danger']}; background-color: {t['danger_dim']};
    border: 1px solid {t['danger']}; border-radius: {r['md']}px; padding: 7px 11px;
}}
QPushButton#projectsDanger:hover {{ background-color: {t['danger']}; color: {t['on_accent']}; }}
QDialog#projectDialog {{ background-color: {t['bg_elevated']}; color: {t['text']}; }}
QDialog#projectDialog QLabel {{ color: {t['text_secondary']}; }}
""".strip() + "\n"




def _veio_night_qss(t: dict, r: dict, fs: dict, side: str) -> str:
    """Expressive VEIO Night-only polish; classic themes keep their original stylesheet."""
    return f"""
# VEIO Night — expressive, web-grade surfaces and human micro-hierarchy ----
QFrame#topbar {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {t['bg_elevated']}, stop:1 {t['surface']});
    border-bottom: 1px solid {t['border']};
}}
QFrame#dashboardCanvas {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['bg_elevated']}, stop:0.58 {t['bg']}, stop:1 {t['surface']});
    border: 1px solid {t['border_strong']};
    border-radius: 26px;
}}
QFrame#dashboardRail {{
    background: qlineargradient(x1:0, y1:0, x2:0.9, y2:1,
        stop:0 {t['bg_elevated']}, stop:1 {t['surface']});
    border: 1px solid {t['border_strong']};
    border-radius: 22px;
}}
QLabel#railLogo {{
    color: {t['accent']};
    background: {t['accent_dim']};
    border: 1px solid {t['border_strong']};
    border-radius: 11px;
    font-size: 22px;
    font-weight: 700;
}}
QLabel#railBrand {{
    color: {t['text']}; font-size: 19px; font-weight: 800;
    letter-spacing: 1.2px; background: transparent;
}}
QToolButton#railButton {{
    color: {t['text_secondary']};
    background: transparent;
    border: 1px solid transparent;
    border-radius: 12px;
    padding: 9px 13px;
    text-align: {side};
    font-size: {fs['body']}px;
}}
QToolButton#railButton:hover {{
    color: {t['text']};
    background: {t['hover']};
    border-color: {t['border']};
}}
QToolButton#railButton:checked {{
    color: {t['accent']};
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {t['selected']}, stop:1 {t['accent_dim']});
    border: 1px solid {t['accent']};
    font-weight: 700;
}}
QFrame#proCard {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['accent_dim']}, stop:1 {t['surface_alt']});
    border: 1px solid {t['accent']};
    border-radius: 18px;
}}
QPushButton#proCardAction {{
    background: {t['accent']}; color: {t['on_accent']};
    border: none; border-radius: 11px; padding: 8px 13px;
    font-weight: 700;
}}
QPushButton#proCardAction:hover {{ background: {t['accent_strong']}; }}

QLabel#dashboardGreeting {{
    color: {t['warn']}; font-size: {fs['body-lg']}px;
    font-weight: 700; background: transparent;
}}
QLabel#dashboardWelcome {{
    color: {t['text']}; font-size: 38px;
    font-weight: 800; background: transparent;
}}
QLabel#dashboardSubtitle {{
    color: {t['text_secondary']}; font-size: {fs['body-lg']}px;
    background: transparent;
}}
QLabel#dashboardListenLabel {{
    color: {t['warn']}; font-family: {FONT_FAMILY_MONO};
    font-size: {fs['caption']}px; font-weight: 700;
    background: transparent;
}}
QLabel#dashboardFooter {{
    color: {t['muted']}; font-size: {fs['caption']}px;
    letter-spacing: 0.8px; background: transparent;
}}
QPushButton#heroListen {{
    color: {t['on_accent']};
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['accent']}, stop:1 {t['accent_strong']});
    border: 1px solid {t['accent']};
    border-radius: 15px;
    padding: 10px 17px;
    font-weight: 800;
}}
QPushButton#heroListen:hover {{
    border-color: {t['warn']};
    background: {t['accent_strong']};
}}
QPushButton#heroListen:checked {{
    color: {t['warn']}; background: {t['selected']};
    border: 1px solid {t['warn']};
}}

QFrame#card {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['surface']}, stop:1 {t['surface_alt']});
    border: 1px solid {t['border']};
    border-radius: 20px;
}}
QFrame#card:hover {{
    border-color: {t['border_strong']};
}}
QLabel#cardIcon {{
    color: {t['accent']}; background: {t['accent_dim']};
    border: 1px solid {t['border']}; border-radius: 13px;
}}
QLabel#cardTitle {{ color: {t['text']}; font-size: {fs['body-lg']}px; font-weight: 800; }}
QLabel#cardDescription {{ color: {t['text_secondary']}; }}
QLabel#cardState {{
    color: {t['success']}; background: {t['success_dim']};
    border: 1px solid {t['success']}; border-radius: {r['pill']}px;
    padding: 3px 9px; font-family: {FONT_FAMILY_MONO}; font-size: {fs['caption']}px;
}}
QPushButton#cardAction {{
    color: {t['accent']}; background: {t['accent_dim']};
    border: 1px solid {t['border']}; border-radius: 11px;
    padding: 8px 13px; font-weight: 700;
}}
QPushButton#cardAction:hover {{ color: {t['text']}; border-color: {t['accent']}; }}

QFrame#quickCard {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['surface']}, stop:1 {t['bg_elevated']});
    border: 1px solid {t['border']};
    border-radius: 18px;
}}
QFrame#quickCard:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['surface_alt']}, stop:1 {t['selected']});
    border: 1px solid {t['accent']};
}}
QLabel#quickCardIcon {{
    color: {t['accent']}; background: {t['accent_dim']};
    border: 1px solid {t['border']}; border-radius: 12px;
}}
QLabel#quickCardTitle {{ color: {t['text']}; font-size: {fs['body']}px; font-weight: 700; }}
QLabel#quickCardDesc {{ color: {t['muted']}; }}
QLabel#quickCardArrow {{ color: {t['warn']}; font-size: 17px; font-weight: 800; }}

QFrame#overviewPanel, QFrame#overviewRow {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['surface']}, stop:1 {t['surface_alt']});
    border: 1px solid {t['border']};
    border-radius: 16px;
}}
QFrame#composerBar, QFrame#composer {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['surface']}, stop:1 {t['bg_elevated']});
    border: 1px solid {t['border_strong']};
    border-radius: 20px;
}}
QFrame#composer[focused="true"], QFrame#composerBar[focused="true"] {{
    border: 1px solid {t['accent']};
}}
QPushButton#askSendButton {{
    color: {t['on_accent']}; background: {t['accent']};
    border: none; border-radius: 14px; min-width: 42px; min-height: 42px;
    font-size: 16px; font-weight: 800;
}}
QPushButton#askSendButton:hover {{ background: {t['accent_strong']}; }}

QFrame#userMessageBubble {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['accent_dim']}, stop:1 {t['selected']});
    border: 1px solid {t['border_strong']};
    border-radius: 18px;
}}
QFrame#assistantMessageBubble {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['surface']}, stop:1 {t['surface_alt']});
    border: 1px solid {t['border']};
    border-radius: 18px;
}}
QFrame#assistantMessageBubble:hover, QFrame#userMessageBubble:hover {{
    border-color: {t['accent']};
}}

QFrame#projectCard, QFrame#projectPanel {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['surface']}, stop:1 {t['bg_elevated']});
    border: 1px solid {t['border']};
    border-radius: 20px;
}}
QFrame#projectCard:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['surface_alt']}, stop:1 {t['selected']});
    border-color: {t['accent']};
}}
QLabel#projectBadge {{
    color: {t['accent']}; background: {t['accent_dim']};
    border: 1px solid {t['border_strong']}; border-radius: 12px;
}}
QLabel#projectStatus[status="active"] {{
    color: {t['success']}; background: {t['success_dim']};
    border-color: {t['success']}; font-weight: 700;
}}
QLabel#projectStatus[status="paused"] {{
    color: {t['warn']}; background: {t['warn_dim']};
    border-color: {t['warn']};
}}
QLabel#projectStatus[status="archived"] {{
    color: {t['muted']}; background: {t['surface_alt']};
}}
QLineEdit#projectsSearch {{
    border-radius: 14px; padding: 10px 14px;
    background: {t['surface_alt']};
}}
QLineEdit#projectsSearch:focus {{
    border: 1px solid {t['accent']};
    background: {t['surface']};
}}
QPushButton#projectsNew {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['accent']}, stop:1 {t['accent_strong']});
    border: 1px solid {t['accent']}; border-radius: 13px;
    padding: 10px 16px; font-weight: 800;
}}
QPushButton#projectsBack, QPushButton#projectsChip {{
    border-radius: 12px; padding: 8px 13px;
}}
QPushButton#projectsChip:checked {{
    color: {t['accent']}; background: {t['accent_dim']};
    border-color: {t['accent']}; font-weight: 700;
}}
 
# VEIO Night — secondary workspaces and human interaction details -----------
QWidget#appWorkspace, QWidget#chatPage, QWidget#pageCanvas,
QWidget#featureGroupOneContent, QWidget#settingsSections,
QWidget#settingsManagementSections {{
    background: transparent;
    border: none;
}}
QLabel#pageTitle {{
    color: {t['text']}; font-size: 28px;
    font-weight: 800; background: transparent;
}}
QLabel#workspaceSubtitle {{
    color: {t['muted']}; font-size: {fs['body']}px;
    background: transparent;
}}
QFrame#sidebar {{
    background: qlineargradient(x1:0, y1:0, x2:0.8, y2:1,
        stop:0 {t['bg_elevated']}, stop:1 {t['surface']});
    border: 1px solid {t['border']};
    border-radius: 18px;
}}
QPushButton#newChat {{
    color: {t['on_accent']};
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {t['accent']}, stop:1 {t['accent_strong']});
    border: 1px solid {t['accent']};
    border-radius: 13px;
    padding: 10px 13px;
    font-weight: 800;
}}
QPushButton#newChat:hover {{
    border-color: {t['warn']};
    background: {t['accent_strong']};
}}
QLineEdit#chatSearch {{
    color: {t['text']}; background: {t['surface_alt']};
    border: 1px solid {t['border']}; border-radius: 13px;
    padding: 10px 12px;
}}
QLineEdit#chatSearch:focus {{
    background: {t['surface']}; border-color: {t['accent']};
}}
QListWidget#chatList {{
    background: transparent; border: none;
    outline: none; padding: 3px;
}}
QListWidget#chatList::item {{
    color: {t['text_secondary']};
    background: transparent;
    border: 1px solid transparent;
    border-radius: 11px;
    padding: 9px 10px;
    margin: 2px 0;
}}
QListWidget#chatList::item:hover {{
    color: {t['text']}; background: {t['hover']};
    border-color: {t['border']};
}}
QListWidget#chatList::item:selected {{
    color: {t['text']}; background: {t['selected']};
    border-color: {t['accent']};
}}
QLabel#sideNote {{
    color: {t['muted']}; background: transparent;
    font-size: {fs['caption']}px;
}}
QPushButton#chatFollowButton {{
    color: {t['accent']}; background: {t['accent_dim']};
    border: 1px solid {t['border_strong']};
    border-radius: {r['pill']}px;
    padding: 7px 13px; font-weight: 700;
}}
QPushButton#chatFollowButton:hover {{
    color: {t['text']}; border-color: {t['accent']};
    background: {t['selected']};
}}
QLabel#streamPreviewLabel {{
    color: {t['warn']}; font-size: {fs['caption']}px;
    font-weight: 700; background: transparent;
}}
QTextBrowser#streamPreview {{
    color: {t['text_secondary']};
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['surface']}, stop:1 {t['bg_elevated']});
    border: 1px solid {t['border_strong']};
    border-radius: 14px; padding: 10px;
}}
QLabel#attachLabel {{
    color: {t['accent']}; background: {t['accent_dim']};
    border: 1px solid {t['border']};
    border-radius: {r['pill']}px;
    padding: 5px 11px; font-size: {fs['caption']}px;
}}

# VEIO Night — refined tabs used by Settings and embedded managers ----------
QTabWidget#settingsSections::pane,
QTabWidget#settingsManagementSections::pane,
QTabWidget::pane {{
    background: {t['surface']};
    border: 1px solid {t['border']};
    border-radius: 15px;
    top: -1px;
}}
QTabBar::tab {{
    color: {t['muted']};
    background: {t['surface_alt']};
    border: 1px solid {t['border']};
    border-bottom: none;
    border-top-left-radius: 11px;
    border-top-right-radius: 11px;
    padding: 9px 15px;
    margin-right: 4px;
    min-height: 18px;
}}
QTabBar::tab:hover {{
    color: {t['text']}; background: {t['hover']};
    border-color: {t['border_strong']};
}}
QTabBar::tab:selected {{
    color: {t['accent']}; background: {t['surface']};
    border-color: {t['accent']}; font-weight: 800;
}}
QTabBar::tab:!selected {{
    margin-top: 3px;
}}
QTabWidget#settingsSections QTabBar::tab,
QTabWidget#settingsManagementSections QTabBar::tab {{
    padding: 10px 17px;
}}
QGroupBox {{
    border: 1px solid {t['border']};
    border-radius: 15px;
    margin-top: 18px;
    padding: 10px 12px 12px 12px;
}}
QGroupBox::title {{
    color: {t['text_secondary']};
    subcontrol-origin: margin;
    {side}: 16px;
    padding: 0 7px;
}}
QCheckBox, QRadioButton {{
    color: {t['text_secondary']};
    spacing: 9px;
    padding: 3px 1px;
}}
QCheckBox:hover, QRadioButton:hover {{ color: {t['text']}; }}
 
# VEIO Night — connected apps, models, skills and plugin marketplace ----------
QWidget#veioAppsCenter, QWidget#veioExtensionsCenter,
QDialog#veioExtensionsCenter {{
    color: {t['text']};
    background: transparent;
}}
QLabel#appsTitle {{
    color: {t['text']}; font-size: 25px; font-weight: 800;
    background: transparent;
}}
QLabel#appsHint {{
    color: {t['muted']}; font-size: {fs['body-sm']}px;
    background: transparent;
}}
QFrame#appTile {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['surface']}, stop:1 {t['bg_elevated']});
    border: 1px solid {t['border']}; border-radius: 18px;
}}
QFrame#appTile:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['surface_alt']}, stop:1 {t['selected']});
    border-color: {t['accent']};
}}
QLabel#appGlyph {{
    color: {t['accent']}; background: {t['accent_dim']};
    border: 1px solid {t['border_strong']}; border-radius: 14px;
    font-size: 20px; font-weight: 800;
}}
QLabel#appName {{
    color: {t['text']}; font-size: {fs['body-lg']}px; font-weight: 800;
    background: transparent;
}}
QLabel#appMeta {{
    color: {t['muted']}; font-size: {fs['caption']}px;
    background: transparent;
}}
QLabel#appMeta[connected="true"] {{
    color: {t['success']}; font-weight: 700;
}}
QLabel#appDescription {{
    color: {t['text_secondary']}; font-size: {fs['body-sm']}px;
    background: transparent;
}}
QPushButton#appPlus {{
    color: {t['on_accent']}; background: {t['accent']};
    border: 1px solid {t['accent']}; border-radius: 17px;
    font-size: 20px; font-weight: 800;
    min-width: 36px; max-width: 36px;
    min-height: 36px; max-height: 36px;
}}
QPushButton#appPlus:hover {{
    background: {t['accent_strong']}; border-color: {t['warn']};
}}
QPushButton#appSecondary, QPushButton#extensionSecondaryAction {{
    color: {t['text_secondary']}; background: {t['surface_alt']};
    border: 1px solid {t['border']}; border-radius: 11px;
    padding: 8px 13px;
}}
QPushButton#appSecondary:hover, QPushButton#extensionSecondaryAction:hover {{
    color: {t['text']}; background: {t['hover']};
    border-color: {t['accent']};
}}
QPushButton#appSecondary:disabled, QPushButton#extensionSecondaryAction:disabled {{
    color: {t['muted']}; background: {t['surface']};
    border-color: {t['border']};
}}
QLineEdit#appSearch, QComboBox#appFilter,
QLineEdit#extensionStoreSearch, QComboBox#extensionStoreCategory,
QLineEdit#oauthClientId, QLineEdit#oauthClientSecret,
QLineEdit#oauthScopes, QLineEdit#secretInput {{
    color: {t['text']}; background: {t['surface_alt']};
    border: 1px solid {t['border']}; border-radius: 13px;
    padding: 9px 12px; selection-background-color: {t['selected']};
}}
QLineEdit#appSearch:focus, QComboBox#appFilter:focus,
QLineEdit#extensionStoreSearch:focus, QComboBox#extensionStoreCategory:focus,
QLineEdit#oauthClientId:focus, QLineEdit#oauthClientSecret:focus,
QLineEdit#oauthScopes:focus, QLineEdit#secretInput:focus {{
    background: {t['surface']}; border-color: {t['accent']};
}}
QLabel#oauthProgress {{
    color: {t['warn']}; background: {t['warn_dim']};
    border: 1px solid {t['border']}; border-radius: 10px;
    padding: 8px 10px;
}}
QPushButton#oauthContinue, QPushButton#extensionPrimaryAction {{
    color: {t['on_accent']};
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {t['accent']}, stop:1 {t['accent_strong']});
    border: 1px solid {t['accent']}; border-radius: 12px;
    padding: 9px 15px; font-weight: 800;
}}
QPushButton#oauthContinue:hover, QPushButton#extensionPrimaryAction:hover {{
    background: {t['accent_strong']}; border-color: {t['warn']};
}}
QPushButton#oauthContinue:disabled, QPushButton#extensionPrimaryAction:disabled {{
    color: {t['muted']}; background: {t['surface_alt']};
    border-color: {t['border']};
}}
QFrame#extensionStoreCard {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['surface']}, stop:1 {t['bg_elevated']});
    border: 1px solid {t['border']}; border-radius: 18px;
}}
QFrame#extensionStoreCard:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['surface_alt']}, stop:1 {t['selected']});
    border-color: {t['accent']};
}}
QLabel#extensionStoreIcon {{
    color: {t['accent']}; background: {t['accent_dim']};
    border: 1px solid {t['border_strong']}; border-radius: 13px;
    font-size: 23px; font-weight: 800;
}}
QLabel#extensionStoreName {{
    color: {t['text']}; font-size: {fs['body-lg']}px;
    font-weight: 800; background: transparent;
}}
QLabel#extensionStoreMeta {{
    color: {t['warn']}; font-size: {fs['caption']}px;
    font-weight: 700; background: transparent;
}}
QLabel#extensionStoreDescription {{
    color: {t['text_secondary']}; font-size: {fs['body-sm']}px;
    background: transparent;
}}
QLabel#extensionSectionHeading {{
    color: {t['text']}; font-size: {fs['title']}px;
    font-weight: 800; background: transparent;
}}
QLabel#extensionCount {{
    color: {t['accent']}; font-size: 24px; font-weight: 800;
    background: {t['accent_dim']}; border: 1px solid {t['border']};
    border-radius: 13px; padding: 5px 12px;
}}
QLabel#extensionTrustNote {{
    color: {t['text_secondary']}; background: {t['surface_alt']};
    border: 1px solid {t['border']}; border-radius: 12px;
    padding: 10px;
}}
QWidget#veioExtensionsUnavailable {{
    background: {t['surface']}; border: 1px solid {t['border']};
    border-radius: 16px;
}}
QDialog#veioSkillCreatorDialog {{
    color: {t['text']};
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['bg_elevated']}, stop:1 {t['surface']});
}}
QDialog#veioSkillCreatorDialog QLabel {{
    color: {t['text_secondary']}; background: transparent;
}}
QDialog#veioSkillCreatorDialog QLineEdit,
QDialog#veioSkillCreatorDialog QTextEdit {{
    color: {t['text']}; background: {t['surface_alt']};
    border: 1px solid {t['border']}; border-radius: 11px;
    padding: 9px;
}}
QDialog#veioSkillCreatorDialog QLineEdit:focus,
QDialog#veioSkillCreatorDialog QTextEdit:focus {{
    border-color: {t['accent']}; background: {t['surface']};
}}

# VEIO Night — study, memory, archive and personal systems ------------------
QDialog#studyCenterDialog, QDialog#personalSystemsCenterDialog,
QDialog#archiveCenterDialog, QDialog#integrationsCenter,
QWidget#integrationsCenter {{
    color: {t['text']};
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['bg_elevated']}, stop:1 {t['bg']});
}}
QDialog#studyCenterDialog QLabel,
QDialog#personalSystemsCenterDialog QLabel,
QDialog#archiveCenterDialog QLabel,
QDialog#integrationsCenter QLabel {{
    color: {t['text_secondary']};
    background: transparent;
}}
QTabWidget#studyCenterTabs::pane,
QTabWidget#personalSystemsTabs::pane,
QTabWidget#featuresCenterSections::pane {{
    background: {t['surface']};
    border: 1px solid {t['border']};
    border-radius: 16px;
}}
QWidget#studySectionPage, QWidget#studyTutorPage,
QWidget#personalSystemsTabPage,
QWidget#windowsAutomationSettingsPage, QWidget#veioFocusSettingsPage {{
    background: transparent;
}}
QTextEdit#studySectionOutput, QTextEdit#studyTutorStatus,
QTextBrowser#personalSystemsOutput, QTextBrowser#veioArchiveDetails,
QTextBrowser#archiveCenterDetails, QTextBrowser#windowsAutomationOutput {{
    color: {t['text_secondary']};
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['surface']}, stop:1 {t['bg_elevated']});
    border: 1px solid {t['border']};
    border-radius: 14px;
    padding: 11px 13px;
    selection-background-color: {t['selected']};
}}
QLineEdit#studyQuestionInput, QLineEdit#studyAnswerInput,
QDialog#studyCenterDialog QLineEdit,
QDialog#personalSystemsCenterDialog QLineEdit,
QDialog#personalSystemsCenterDialog QComboBox,
QDialog#personalSystemsCenterDialog QSpinBox,
QDialog#personalSystemsCenterDialog QDoubleSpinBox,
QLineEdit#archiveCenterSearch, QSpinBox#archiveCenterRetentionDays,
QLineEdit#archiveSearchInput, QLineEdit#archiveTagFilter,
QLineEdit#archiveNewTags, QLineEdit#archiveSelectedTags,
QLineEdit#archiveRetentionDays, QLineEdit#semanticMemorySearch {{
    color: {t['text']}; background: {t['surface_alt']};
    border: 1px solid {t['border']}; border-radius: 12px;
    padding: 8px 11px;
    selection-background-color: {t['selected']};
}}
QLineEdit#studyQuestionInput:focus, QLineEdit#studyAnswerInput:focus,
QDialog#personalSystemsCenterDialog QLineEdit:focus,
QDialog#personalSystemsCenterDialog QComboBox:focus,
QDialog#personalSystemsCenterDialog QSpinBox:focus,
QDialog#personalSystemsCenterDialog QDoubleSpinBox:focus,
QLineEdit#archiveCenterSearch:focus, QLineEdit#archiveSearchInput:focus,
QLineEdit#archiveTagFilter:focus, QLineEdit#archiveNewTags:focus,
QLineEdit#archiveSelectedTags:focus, QLineEdit#archiveRetentionDays:focus,
QLineEdit#semanticMemorySearch:focus {{
    border-color: {t['accent']}; background: {t['surface']};
}}
QPushButton#studyActionButton, QPushButton#tutorStart,
QPushButton#tutorAnswer, QPushButton#tutorHint,
QPushButton#tutorReveal, QPushButton#studyCenterNext,
QPushButton#personalSystemsAction,
QPushButton#semanticMemoryRefresh, QPushButton#semanticMemoryDelete,
QPushButton#semanticMemoryExport,
QPushButton#archivePickButton, QPushButton#archiveIndexButton,
QPushButton#archiveSearchButton, QPushButton#archiveRefreshButton,
QPushButton#archiveUpdateTagsButton, QPushButton#archiveViewContentButton,
QPushButton#archiveSaveRetentionButton, QPushButton#archivePreviewExpiredButton,
QPushButton#archivePurgeExpiredButton, QPushButton#archiveCenterAdd,
QPushButton#archiveCenterOpen, QPushButton#archiveCenterTag,
QPushButton#archiveCenterRemove, QPushButton#archiveCenterDuplicates,
QPushButton#archiveCenterSaveRetention, QPushButton#archiveCenterPurge,
QPushButton#integrationTestButton,
QPushButton#windowsAutomationScan, QPushButton#windowsAutomationFeatures,
QPushButton#personalSystemsClose, QPushButton#studyCloseButton {{
    color: {t['text_secondary']}; background: {t['surface_alt']};
    border: 1px solid {t['border']}; border-radius: 11px;
    padding: 8px 12px; font-weight: 650;
}}
QPushButton#studyActionButton:hover, QPushButton#tutorStart:hover,
QPushButton#tutorAnswer:hover, QPushButton#tutorHint:hover,
QPushButton#tutorReveal:hover, QPushButton#studyCenterNext:hover,
QPushButton#personalSystemsAction:hover,
QPushButton#semanticMemoryRefresh:hover, QPushButton#semanticMemoryDelete:hover,
QPushButton#semanticMemoryExport:hover,
QPushButton#archivePickButton:hover, QPushButton#archiveIndexButton:hover,
QPushButton#archiveSearchButton:hover, QPushButton#archiveRefreshButton:hover,
QPushButton#archiveUpdateTagsButton:hover, QPushButton#archiveViewContentButton:hover,
QPushButton#archiveSaveRetentionButton:hover, QPushButton#archivePreviewExpiredButton:hover,
QPushButton#archivePurgeExpiredButton:hover, QPushButton#archiveCenterAdd:hover,
QPushButton#archiveCenterOpen:hover, QPushButton#archiveCenterTag:hover,
QPushButton#archiveCenterRemove:hover, QPushButton#archiveCenterDuplicates:hover,
QPushButton#archiveCenterSaveRetention:hover, QPushButton#archiveCenterPurge:hover,
QPushButton#integrationTestButton:hover,
QPushButton#windowsAutomationScan:hover, QPushButton#windowsAutomationFeatures:hover {{
    color: {t['text']}; background: {t['hover']};
    border-color: {t['accent']};
}}
QPushButton#studyCenterNext, QPushButton#archiveIndexButton,
QPushButton#tutorStart, QPushButton#tutorAnswer {{
    color: {t['on_accent']};
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {t['accent']}, stop:1 {t['accent_strong']});
    border-color: {t['accent']}; font-weight: 800;
}}
QPushButton#studyCenterNext:hover, QPushButton#archiveIndexButton:hover,
QPushButton#tutorStart:hover, QPushButton#tutorAnswer:hover {{
    color: {t['on_accent']}; background: {t['accent_strong']};
}}

QDialog#studyCenterDialog QTabBar::tab,
QDialog#personalSystemsCenterDialog QTabBar::tab,
QDialog#archiveCenterDialog QTabBar::tab {{
    padding: 9px 15px; margin: 3px 2px;
}}
QLabel#semanticMemoryNote, QLabel#semanticMemoryFeedback {{
    color: {t['text_secondary']}; background: {t['surface_alt']};
    border: 1px solid {t['border']}; border-radius: 11px;
    padding: 8px 11px;
}}
QPushButton#tutorHint, QPushButton#tutorReveal {{
    color: {t['warn']}; background: {t['warn_dim']};
    border-color: {t['warn']};
}}
QPushButton#tutorHint:hover, QPushButton#tutorReveal:hover {{
    color: {t['text']}; background: {t['selected']};
}}
QLabel#studyNextReason {{
    color: {t['warn']}; background: {t['warn_dim']};
    border: 1px solid {t['border']}; border-radius: 12px;
    padding: 9px 12px; font-weight: 650;
}}
QDialog#personalSystemsCenterDialog QLabel#statusWarning {{
    color: {t['warn']}; background: {t['warn_dim']};
    border: 1px solid {t['warn']}; border-radius: 11px;
    padding: 9px 12px;
}}
QListWidget#archiveCenterItems, QListWidget#veioArchiveItems,
QListWidget#semanticMemoryItems {{
    color: {t['text_secondary']};
    background: {t['surface']};
    border: 1px solid {t['border']};
    border-radius: 14px; padding: 6px;
    outline: none;
}}
QListWidget#archiveCenterItems::item, QListWidget#veioArchiveItems::item,
QListWidget#semanticMemoryItems::item {{
    border: 1px solid transparent; border-radius: 10px;
    padding: 9px 10px; margin: 2px;
}}
QListWidget#archiveCenterItems::item:hover, QListWidget#veioArchiveItems::item:hover,
QListWidget#semanticMemoryItems::item:hover {{
    color: {t['text']}; background: {t['hover']};
    border-color: {t['border']};
}}
QListWidget#archiveCenterItems::item:selected, QListWidget#veioArchiveItems::item:selected,
QListWidget#semanticMemoryItems::item:selected {{
    color: {t['text']}; background: {t['selected']};
    border-color: {t['accent']};
}}
QLabel#archiveCenterTitle, QLabel#archiveRetentionTitle {{
    color: {t['text']}; font-size: {fs['title']}px;
    font-weight: 800; background: transparent;
}}
QLabel#archiveCenterStats, QLabel#archiveStatsLabel {{
    color: {t['success']}; background: {t['success_dim']};
    border: 1px solid {t['border']}; border-radius: 11px;
    padding: 8px 11px; font-weight: 700;
}}
QLabel#archiveCenterStatus, QLabel#archiveRetentionNote,
QLabel#archivePickedFile, QLabel#semanticMemoryFeedback,
QLabel#semanticMemoryNote, QLabel#integrationsResult,
QLabel#windowsAutomationStatus {{
    color: {t['text_secondary']}; background: {t['surface_alt']};
    border: 1px solid {t['border']}; border-radius: 11px;
    padding: 8px 11px;
}}
QLabel#archiveLegacyBackupNotice {{
    color: {t['warn']}; background: {t['warn_dim']};
    border: 1px solid {t['warn']}; border-radius: 12px;
    padding: 10px 12px;
}}
QLabel#archiveUnprotectedLegacyContentNotice,
QLabel#archiveMigrationErrorNotice {{
    color: {t['danger']}; background: {t['danger_dim']};
    border: 1px solid {t['danger']}; border-radius: 12px;
    padding: 10px 12px; font-weight: 700;
}}
QWidget#veioSmartArchivePanel {{
    background: transparent; border: none;
}}
QPushButton#integrationTestButton:disabled {{
    color: {t['muted']}; background: {t['surface']};
    border-color: {t['border']};
}}

# VEIO Night — shared native controls for every secondary center -----------
QDialog {{
    color: {t['text']};
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['bg_elevated']}, stop:0.55 {t['bg']}, stop:1 {t['surface']});
}}
QDialogButtonBox QPushButton {{
    min-height: 30px;
    padding: 7px 15px;
    border-radius: 11px;
}}
QDialogButtonBox QPushButton[role="primary"],
QDialogButtonBox QPushButton#saveButton {{
    color: {t['on_accent']};
    background: {t['accent']};
    border-color: {t['accent']};
    font-weight: 800;
}}
QDialogButtonBox QPushButton:default {{
    border-color: {t['accent']};
    font-weight: 800;
}}

QTextBrowser {{
    color: {t['text_secondary']};
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {t['surface']}, stop:1 {t['bg_elevated']});
    border: 1px solid {t['border']};
    border-radius: 13px;
    padding: 10px 12px;
    selection-background-color: {t['selected']};
    selection-color: {t['text']};
}}
QTextBrowser:focus {{
    border-color: {t['accent']};
}}
QTextBrowser#messageBody {{
    background: transparent;
    border: none;
    padding: 0;
}}
QPlainTextEdit, QTextEdit {{
    selection-background-color: {t['selected']};
    selection-color: {t['text']};
}}
QComboBox {{
    min-height: 25px;
}}
QComboBox::drop-down {{
    width: 30px;
    border: none;
    border-left: 1px solid {t['border']};
    border-top-right-radius: 11px;
    border-bottom-right-radius: 11px;
    background: {t['surface']};
}}
QComboBox QAbstractItemView {{
    padding: 5px;
    outline: none;
}}
QAbstractSpinBox, QSpinBox, QDoubleSpinBox,
QDateEdit, QTimeEdit, QDateTimeEdit {{
    color: {t['text']};
    background: {t['surface_alt']};
    border: 1px solid {t['border']};
    border-radius: 11px;
    padding: 7px 10px;
    min-height: 24px;
    selection-background-color: {t['selected']};
}}
QAbstractSpinBox:focus, QSpinBox:focus, QDoubleSpinBox:focus,
QDateEdit:focus, QTimeEdit:focus, QDateTimeEdit:focus {{
    border-color: {t['accent']};
    background: {t['surface']};
}}
QAbstractSpinBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled,
QDateEdit:disabled, QTimeEdit:disabled, QDateTimeEdit:disabled {{
    color: {t['muted']}; background: {t['surface']};
    border-color: {t['border']};
}}
QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {{
    width: 20px;
    border: none;
    background: transparent;
}}
QAbstractSpinBox::up-button:hover, QAbstractSpinBox::down-button:hover {{
    background: {t['hover']};
}}

QSlider:horizontal {{ min-height: 24px; }}
QSlider::groove:horizontal {{
    height: 6px;
    background: {t['surface_alt']};
    border: 1px solid {t['border']};
    border-radius: 3px;
}}
QSlider::sub-page:horizontal {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {t['accent_strong']}, stop:1 {t['accent']});
    border-radius: 3px;
}}
QSlider::add-page:horizontal {{
    background: {t['surface_alt']};
    border-radius: 3px;
}}
QSlider::handle:horizontal {{
    width: 17px; height: 17px;
    margin: -6px 0;
    background: {t['text']};
    border: 3px solid {t['accent']};
    border-radius: 9px;
}}
QSlider::handle:horizontal:hover {{
    background: {t['accent']};
    border-color: {t['warn']};
}}
QSlider::handle:horizontal:disabled {{
    background: {t['surface_alt']};
    border-color: {t['border']};
}}

QTableView, QTableWidget, QTreeView, QTreeWidget {{
    color: {t['text_secondary']};
    background: {t['surface']};
    alternate-background-color: {t['surface_alt']};
    border: 1px solid {t['border']};
    border-radius: 13px;
    gridline-color: {t['border']};
    selection-background-color: {t['selected']};
    selection-color: {t['text']};
    outline: none;
}}
QTableView::item, QTableWidget::item, QTreeView::item, QTreeWidget::item {{
    padding: 7px;
    border-bottom: 1px solid {t['border']};
}}
QTableView::item:hover, QTableWidget::item:hover,
QTreeView::item:hover, QTreeWidget::item:hover {{
    background: {t['hover']};
    color: {t['text']};
}}
QHeaderView::section {{
    color: {t['text']};
    background: {t['surface_alt']};
    border: none;
    border-bottom: 1px solid {t['border_strong']};
    padding: 9px 11px;
    font-weight: 800;
}}
QTableCornerButton::section {{
    background: {t['surface_alt']};
    border: none;
    border-bottom: 1px solid {t['border_strong']};
}}

QProgressBar {{
    color: {t['text']};
    background: {t['surface_alt']};
    border: 1px solid {t['border']};
    border-radius: 6px;
    min-height: 10px;
    max-height: 14px;
    text-align: center;
}}
QProgressBar::chunk {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {t['accent_strong']}, stop:1 {t['success']});
    border-radius: 5px;
}}
QStatusBar {{
    color: {t['muted']};
    background: {t['bg_elevated']};
    border-top: 1px solid {t['border']};
}}
QStatusBar::item {{ border: none; }}

QToolButton {{
    color: {t['text_secondary']};
    background: {t['surface_alt']};
    border: 1px solid {t['border']};
    border-radius: 10px;
    padding: 5px 8px;
}}
QToolButton:hover {{
    color: {t['text']};
    background: {t['hover']};
    border-color: {t['accent']};
}}
QToolButton:checked {{
    color: {t['accent']};
    background: {t['accent_dim']};
    border-color: {t['accent']};
}}
QToolButton#railButton {{
    background: transparent;
    border: 1px solid transparent;
    border-radius: 12px;
}}
QToolButton#railButton:hover {{
    background: {t['hover']};
    border-color: {t['border']};
}}
QToolButton#railButton:checked {{
    background: {t['selected']};
    border-color: {t['accent']};
}}
QToolButton#dashboardMenuButton {{
    background: transparent;
    border: none;
}}

QScrollArea {{
    background: transparent;
    border: none;
}}
QFrame[frameShape="4"] {{
    color: {t['border']};
    background: transparent;
    border-color: {t['border']};
}}
QLabel[role="eyebrow"] {{
    color: {t['warn']};
    font-size: {fs['caption']}px;
    font-weight: 800;
    letter-spacing: 0.7px;
}}
QLabel[role="muted"] {{ color: {t['muted']}; }}
QPushButton:focus, QToolButton:focus, QComboBox:focus,
QCheckBox:focus, QRadioButton:focus, QSlider:focus {{
    outline: none;
}}
\n\n""".strip() + "\n"

def menu_qss(name: str = 'dark', accent: str | None = None, font_scale: float = 1.0,
             direction: str | None = None) -> str:
    """Standalone stylesheet for context menus (uses elevated surfaces)."""
    t = build_theme(name, accent)
    r = RADIUS
    side = 'right' if (direction or 'rtl') != 'ltr' else 'left'
    item_padding = '7px 24px 7px 16px' if side == 'right' else '7px 16px 7px 24px'
    qss = f"""
QMenu {{
    background-color: {t['bg_elevated']};
    color: {t['text']};
    border: 1px solid {t['border_strong']};
    border-radius: {r['lg']}px;
    padding: 4px;
}}
QMenu::item {{ padding: {item_padding}; border-radius: {r['sm']}px; }}
QMenu::item:selected {{ background-color: {t['selected']}; }}
QMenu::item:disabled {{ color: {t['muted']}; }}
QMenu::separator {{ height: 1px; background: {t['border']}; margin: 4px 8px; }}
""".strip() + "\n"

def menu_qss(name: str = 'dark', accent: str | None = None, font_scale: float = 1.0,
             direction: str | None = None) -> str:
    """Standalone stylesheet for context menus (uses elevated surfaces)."""
    t = build_theme(name, accent)
    r = RADIUS
    side = 'right' if (direction or 'rtl') != 'ltr' else 'left'
    item_padding = '7px 24px 7px 16px' if side == 'right' else '7px 16px 7px 24px'
    qss = f"""
QMenu {{
    background-color: {t['bg_elevated']};
    color: {t['text']};
    border: 1px solid {t['border_strong']};
    border-radius: {r['lg']}px;
    padding: 4px;
}}
QMenu::item {{ padding: {item_padding}; border-radius: {r['sm']}px; }}
QMenu::item:selected {{ background-color: {t['selected']}; }}
QMenu::item:disabled {{ color: {t['muted']}; }}
QMenu::separator {{ height: 1px; background: {t['border']}; margin: 4px 8px; }}
""".strip() + "\n"
    return _apply_font_scale(qss, font_scale)


def command_palette_qss(name: str = 'dark', accent: str | None = None, font_scale: float = 1.0,
                        direction: str | None = None) -> str:
    """Stylesheet for the quick command palette (Ctrl+K) — elevated surfaces, menus-like."""
    t = build_theme(name, accent)
    r = RADIUS
    sp = SPACING
    fs = FONT_SIZES
    side = 'right' if (direction or 'rtl') != 'ltr' else 'left'
    row_padding = '6px 24px 6px 16px' if side == 'right' else '6px 16px 6px 24px'
    qss = f"""
QDialog#commandPalette {{
    background-color: {t['bg_elevated']};
    color: {t['text']};
    border: 1px solid {t['border_strong']};
    border-radius: {r['lg']}px;
}}
QLineEdit#commandPaletteInput {{
    background: transparent;
    border: none;
    border-bottom: 1px solid {t['border']};
    border-radius: 0px;
    color: {t['text']};
    font-family: {FONT_FAMILY};
    font-size: {fs['body-lg']}px;
    padding: 12px 16px 10px 16px;
    selection-background-color: {t['selected']};
}}
QListWidget#commandPaletteList {{
    background: transparent;
    border: none;
    outline: none;
    padding: 4px 6px 8px 6px;
}}
QListWidget#commandPaletteList::item {{ padding: {row_padding}; border-radius: {r['sm']}px; color: {t['text']}; }}
QListWidget#commandPaletteList::item:selected {{ background-color: {t['selected']}; color: {t['text']}; }}
QListWidget#commandPaletteList::item:hover {{ background-color: {t['hover']}; }}
QLabel#commandRowLabel {{ background: transparent; color: {t['text']}; font-family: {FONT_FAMILY}; font-size: {fs['body']}px; }}
QLabel#commandRowHint {{ background: transparent; color: {t['muted']}; font-family: {FONT_FAMILY_MONO}; font-size: {fs['caption']}px; }}
QLabel#commandSectionLabel {{ background: transparent; color: {t['muted']}; font-family: {FONT_FAMILY}; font-size: {fs['caption']}px; font-weight: 700; padding: 8px 16px 2px 16px; }}
QLabel#commandPaletteEmpty {{ background: transparent; color: {t['muted']}; font-family: {FONT_FAMILY}; font-size: {fs['body']}px; padding: 18px 16px; }}
""".strip() + "\n"
    return _apply_font_scale(qss, font_scale)


def _composer_qss_base(focused: bool = False, name: str = 'dark', accent: str | None = None,
                 font_scale: float = 1.0) -> str:
    """Inline style for the floating composer; strong edge, accent while typing."""
    t = build_theme(name, accent)
    border = t['accent'] if focused else t['border_strong']
    return _apply_font_scale(
        f"QFrame#composer {{ background-color: {t['surface']};"
        f" border: 1px solid {border};"
        f" border-radius: {RADIUS['pill']}px; }}",
        font_scale,
    )


def mono_window_qss(name: str = 'mono_dark', accent: str | None = None) -> str:
    """Mono Ink overrides - hard 2px lines, flat geometric corners, ink fills.

    Appended after the base stylesheet so these declarations win without
    duplicating every selector from _window_qss. Only used for themes whose
    name starts with 'mono'.
    """
    t = build_theme(name, accent)
    return f"""
# Mono Ink - strong lines -------------------------------------------------
QFrame#card, QDialog QFrame[frameShape="4"] {{
    border: 2px solid {t['border_strong']};
    border-radius: 0px;
}}
QFrame#topbar {{ border-bottom: 2px solid {t['border_strong']}; }}
QFrame#sidebar, QFrame#dashboardRail {{
    border: 2px solid {t['border_strong']};
    border-radius: 0px;
}}
QFrame#proCard, QFrame#suggestionCard, QFrame#quickCard, QFrame#overviewPanel {{
    border: 2px solid {t['border_strong']};
    border-radius: 0px;
}}
QFrame#composer {{ border: 2px solid {t['border_strong']}; }}
QToolButton#railButton {{
    background-color: {t['bg']};
    border: 1px solid {t['border']};
    border-radius: 0px;
}}
QToolButton#railButton:hover {{
    background-color: {t['hover']};
    border: 1px solid {t['border_strong']};
}}
QToolButton#railButton:checked {{
    background-color: {t['bg']};
    border: 2px solid {t['accent']};
    color: {t['text']};
    font-weight: 700;
}}
QLabel#railLogo {{
    border: 2px solid {t['border_strong']};
    border-radius: 0px;
    font-weight: 800;
}}
QLabel#brand {{ letter-spacing: 2.5px; }}
QLabel#modelChip {{ border: 1px solid {t['border_strong']}; border-radius: 0px; }}
QPushButton#send {{
    background-color: {t['text']};
    color: {t['bg']};
    border: 2px solid {t['border_strong']};
    font-weight: 700;
}}
QPushButton#send:hover {{
    background-color: {t['accent']};
    color: {t['on_accent']};
}}
#chip {{ border: 1px solid {t['border_strong']}; border-radius: 0px; }}
#searchField, #askField, #composerInput {{
    border: 1px solid {t['border_strong']};
    border-radius: 0px;
}}
"""


def composer_qss(focused: bool = False, name: str = 'dark', accent: str | None = None,
                 font_scale: float = 1.0) -> str:
    """Public composer stylesheet; glass themes use the rounded translucent VEIO composer."""
    sheet = _composer_qss_base(focused, name, accent, font_scale)
    t = build_theme(name, accent)
    if str(name).startswith('mono'):
        sheet = sheet.replace(f"border: 1px solid {t['border']}",
                              f"border: 2px solid {t['border_strong']}")
    if name in ('violet_glass', 'sky_glass', 'glass_light', 'classic_glass'):
        border = t['accent'] if focused else _rgba(t['border'], .70)
        sheet += f"""
QFrame#composerFrame {{
    background-color: {_rgba(t['surface'], .58)};
    border: 1px solid {border};
    border-radius: 26px;
}}
QFrame#composerFrame QTextEdit {{
    background-color: transparent;
    border: none;
}}
"""
    return sheet


# ---- Glass UI chrome -------------------------------------------------------
def _rgba(hex_color: str, alpha: float) -> str:
    value = str(hex_color).lstrip("#")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    try:
        red, green, blue = (int(value[i:i + 2], 16) for i in (0, 2, 4))
    except (TypeError, ValueError):
        return str(hex_color)
    return f"rgba({red}, {green}, {blue}, {max(0.0, min(1.0, alpha)):.2f})"


def glass_extras_qss(name: str = "dark", accent: str | None = None) -> str:
    """Additional frosted controls; appended to the current VEIO theme, not a replacement."""
    t = build_theme(name, accent)
    return f"""
QLabel#lunaStatus {{
    color: {t['muted']}; background-color: {_rgba(t['surface_alt'], .62)};
    border: 1px solid {_rgba(t['border'], .70)}; border-radius: 12px; padding: 4px 10px;
}}
QLabel#lunaStatus[state="thinking"], QLabel#lunaStatus[state="searching"],
QLabel#lunaStatus[state="reading"], QLabel#lunaStatus[state="planning"],
QLabel#lunaStatus[state="executing"] {{ color: {t['accent']}; border-color: {_rgba(t['accent'], .65)}; }}
QLabel#lunaStatus[state="completed"] {{ color: {t['success']}; border-color: {_rgba(t['success'], .6)}; }}
QLabel#lunaStatus[state="failed"] {{ color: {t['danger']}; border-color: {_rgba(t['danger'], .6)}; }}
QLabel#lunaStatus[state="waiting"] {{ color: {t['warn']}; border-color: {_rgba(t['warn'], .6)}; }}
QPushButton#composerPlus {{
    background-color: {_rgba(t['surface_alt'], .75)}; color: {t['text']};
    border: 1px solid {_rgba(t['border_strong'], .70)}; border-radius: 18px; font-size: 20px;
}}
QPushButton#composerPlus:hover {{ background-color: {t['hover']}; border-color: {t['accent']}; }}
QPushButton#composerPlus[active="true"] {{ color: {t['accent']}; border-color: {t['accent']}; }}
QPushButton#attachChip {{
    background-color: {_rgba(t['surface_alt'], .72)}; border: 1px solid {_rgba(t['border'], .7)};
    border-radius: 13px; padding: 4px 10px; color: {t['text_secondary']};
}}
QPushButton#attachChip:hover {{ border-color: {t['danger']}; color: {t['danger']}; }}
QMenu#composerMenu {{
    background-color: {_rgba(t['bg_elevated'], .96)}; border: 1px solid {_rgba(t['border_strong'], .8)};
    border-radius: 15px; padding: 7px; color: {t['text']};
}}
QMenu#composerMenu::item {{ padding: 8px 18px; border-radius: 9px; }}
QMenu#composerMenu::item:selected {{ background-color: {t['hover']}; }}
QMenu#composerMenu::item:checked {{ color: {t['accent']}; }}
QMenu#composerMenu::separator {{ height: 1px; background: {_rgba(t['border'], .6)}; margin: 6px 9px; }}
QFrame#dashboardRail {{ border-radius: 20px; }}

QWidget#topbarHolder {{ background: transparent; }}
QFrame#topbar {{
    background-color: {_rgba(t['surface'], .62)};
    border: 1px solid {_rgba(t['border'], .60)};
    border-radius: 18px;
}}
QLabel#chatTitle {{
    color: {t['text']}; background: transparent; font-weight: 650;
    padding: 0 6px;
}}
QToolButton#providerSelector {{
    background-color: {_rgba(t['surface_alt'], .58)};
    border: 1px solid {_rgba(t['border'], .65)};
    border-radius: 15px; padding: 5px 11px; color: {t['text']};
}}
QToolButton#modelChip {{
    background-color: {_rgba(t['surface_alt'], .72)};
    color: {t['text_secondary']}; border: 1px solid {_rgba(t['border'], .72)};
    border-radius: 14px; padding: 4px 10px;
}}
QToolButton#modelChip:hover {{
    color: {t['text']}; background-color: {t['hover']}; border-color: {_rgba(t['accent'], .75)};
}}
QToolButton#modelChip::menu-indicator {{ image: none; width: 0; }}
QPushButton#chip {{
    background-color: {_rgba(t['surface'], .55)};
    border: 1px solid {_rgba(t['border'], .58)};
    border-radius: 16px; padding: 9px 14px; color: {t['text_secondary']};
}}
QPushButton#chip:hover {{ background-color: {t['hover']}; border-color: {_rgba(t['accent'], .75)}; }}
QWidget#chatTranscript, QWidget#chatTranscriptBody {{ background: transparent; }}
QFrame#userMessageBubble {{
    background-color: {_rgba(t['accent_dim'], .88)};
    border: 1px solid {_rgba(t['accent'], .52)}; border-radius: 20px;
}}
QFrame#assistantMessageBubble {{
    background-color: {_rgba(t['surface'], .62)};
    border: 1px solid {_rgba(t['border'], .58)}; border-radius: 20px;
}}
QLabel#messageTimestamp {{ color: {t['muted']}; font-size: 10px; background: transparent; }}
QWidget#messageActionToolbar {{ background: transparent; }}
QToolButton#messageActionButton {{
    background-color: {_rgba(t['surface_alt'], .65)};
    border: 1px solid {_rgba(t['border'], .50)}; border-radius: 9px;
}}
QToolButton#messageActionButton:hover {{ border-color: {t['accent']}; }}
QPushButton#topIcon, QPushButton#windowButton {{
    background-color: transparent; color: {t['text_secondary']};
    border: 1px solid transparent; border-radius: 10px;
}}
QPushButton#topIcon:hover, QPushButton#windowButton:hover {{
    background-color: {t['hover']}; border-color: {_rgba(t['border'], .65)};
}}
QPushButton#windowCloseButton {{
    background-color: transparent; border: 1px solid transparent;
    border-radius: 9px; color: {t['muted']};
}}
QPushButton#windowCloseButton:hover {{
    background-color: {t['danger_dim']}; border-color: {_rgba(t['danger'], .6)}; color: {t['danger']};
}}
QPushButton#accountChip {{
    background-color: {_rgba(t['surface_alt'], .75)}; color: {t['text']};
    border: 1px solid {_rgba(t['border'], .7)}; border-radius: 16px; font-weight: 700;
}}
QPushButton#accountChip:hover {{ border-color: {t['accent']}; }}
QWidget#projectsPage, QWidget#projectsGrid, QWidget#projectDetailBody,
QScrollArea#projectsScroll {{ background: transparent; }}
QLabel#projectsTitle {{ color: {t['text']}; font-size: 22px; font-weight: 700; background: transparent; }}
QLabel#projectsSubtitle, QLabel#projectsEmpty {{ color: {t['muted']}; background: transparent; }}
QLabel#projectError {{ color: {t['danger']}; }}
QLineEdit#projectsSearch {{
    background-color: {_rgba(t['surface'], .60)}; border: 1px solid {_rgba(t['border'], .60)};
    border-radius: 14px; padding: 7px 12px; color: {t['text']};
}}
QLineEdit#projectsSearch:focus {{ border-color: {t['accent']}; }}
QPushButton#projectsNew {{
    background-color: {t['accent']}; color: {t['on_accent']}; border: none;
    border-radius: 14px; padding: 8px 16px; font-weight: 600;
}}
QPushButton#projectsNew:hover {{ background-color: {t['accent_strong']}; }}
QPushButton#projectsChip, QPushButton#projectsBack {{
    background-color: {_rgba(t['surface_alt'], .55)}; color: {t['text_secondary']};
    border: 1px solid {_rgba(t['border'], .55)}; border-radius: 14px; padding: 6px 14px;
}}
QPushButton#projectsChip:checked {{
    background-color: {t['accent_dim']}; color: {t['accent']};
    border-color: {_rgba(t['accent'], .65)};
}}
QFrame#projectCard {{
    background-color: {_rgba(t['surface'], .58)};
    border: 1px solid {_rgba(t['border'], .55)}; border-radius: 20px;
}}
QFrame#projectCard:hover {{
    background-color: {_rgba(t['surface_alt'], .78)};
    border-color: {_rgba(t['accent'], .70)};
}}
QFrame#projectCard QLabel {{ background: transparent; }}
QLabel#projectBadge {{
    background-color: {t['accent_dim']}; color: {t['accent']};
    border-radius: 12px; font-weight: 700; font-size: 16px;
}}
QLabel#projectTitle {{ color: {t['text']}; font-size: 15px; font-weight: 600; }}
QLabel#projectDescription {{ color: {t['text_secondary']}; }}
QLabel#projectTags {{ color: {t['accent']}; font-size: 11px; }}
QLabel#projectFacts, QLabel#projectUpdated {{ color: {t['muted']}; font-size: 11px; }}
QLabel#projectStatus {{
    color: {t['muted']}; border: 1px solid {_rgba(t['border'], .60)};
    border-radius: 10px; padding: 2px 9px; font-size: 11px;
}}
QLabel#projectStatus[status="active"] {{ color: {t['success']}; border-color: {_rgba(t['success'], .55)}; }}
QLabel#projectStatus[status="paused"] {{ color: {t['warn']}; border-color: {_rgba(t['warn'], .55)}; }}
QFrame#projectPanel {{
    background-color: {_rgba(t['surface'], .50)};
    border: 1px solid {_rgba(t['border'], .50)}; border-radius: 18px;
}}
QFrame#projectPanel QLabel {{ background: transparent; }}
QLabel#projectPanelTitle {{ color: {t['text']}; font-weight: 600; font-size: 13px; }}
"""


def frost_pages_qss(name: str = "dark", accent: str | None = None,
                    direction: str | None = None) -> str:
    """قسم صفحات Frost الموحّد — النظام 29 (ux_intelligence).

    يغطي كل أسماء العناصر المستخدمة في وحدات modules/ui والتي كانت بلا تغطية
    في الثيم الموحد (controls/forms/overlays/navigation/panels/workspace/
    settings/notifications، ولوحات الاسترجاع ومحاكي القرار وتحليل البيانات
    ومركز التطبيقات). قواعد بلا نوع في المحدد (‎#name) حتى تنسجم مع أي صنف Qt،
    وكل لون مشتق من أدوار الثيم، والاتجاه يُحترم عبر side بلا محاذاة ثابتة
    تكسر العربية. يُلحق بكل الثيمات عبر window_qss، وتُثبَّت الحواف في mono.
    """
    t = build_theme(name, accent)
    r = RADIUS
    sp = SPACING
    fs = FONT_SIZES
    side = 'right' if (direction or 'rtl') != 'ltr' else 'left'
    is_mono = str(name).startswith('mono')
    card_r = 0 if is_mono else r['lg']
    chip_r = 0 if is_mono else r['md']
    return f"""
# Frost pages (system 29) - shared controls ---------------------------------
#veioActionButton {{ background-color: {_rgba(t['accent_dim'], .70)}; color: {t['accent']}; border: 1px solid {_rgba(t['accent'], .55)}; border-radius: {chip_r}px; padding: 6px {sp['lg']}px; font-size: {fs['body']}px; }}
#veioActionButton:hover {{ background-color: {_rgba(t['accent'], .32)}; border-color: {t['accent']}; }}
#veioActionButton:disabled {{ color: {t['muted']}; border-color: {_rgba(t['border'], .5)}; }}
#veioIconAction {{ background: transparent; border: none; border-radius: {chip_r}px; color: {t['text_secondary']}; padding: 4px; }}
#veioIconAction:hover {{ background-color: {t['hover']}; color: {t['text']}; }}
#veioToggleChip {{ background-color: {_rgba(t['surface_alt'], .60)}; color: {t['text_secondary']}; border: 1px solid {_rgba(t['border'], .58)}; border-radius: {chip_r}px; padding: 5px {sp['lg']}px; }}
#veioToggleChip:checked {{ background-color: {t['accent_dim']}; color: {t['accent']}; border-color: {_rgba(t['accent'], .65)}; }}
#veioSearchField {{
    background-color: {_rgba(t['surface'], .45)};
    border: 1px solid {_rgba(t['border'], .5)}; border-radius: {card_r}px;
}}
#veioSearchInput {{ background: transparent; border: none; color: {t['text']}; font-size: {fs['body']}px; }}
#veioFilterBar {{
    background-color: {_rgba(t['surface'], .40)};
    border: 1px solid {_rgba(t['border'], .45)}; border-radius: {card_r}px;
}}
#veioStatusBadge {{ color: {t['text_secondary']}; background-color: {_rgba(t['surface_alt'], .62)}; border: 1px solid {_rgba(t['border'], .58)}; border-radius: {chip_r}px; padding: 2px 9px; font-size: 11px; }}
#veioSectionHeader {{ background: transparent; border: none; border-bottom: 1px solid {_rgba(t['border'], .45)}; }}
#veioSectionTitle {{ color: {t['text']}; font-weight: 600; font-size: {fs['title-sm']}px; background: transparent; }}
#veioSectionSubtitle {{ color: {t['text_secondary']}; background: transparent; }}
#veioEmptyState {{
    background-color: {_rgba(t['surface'], .35)};
    border: 1px solid {_rgba(t['border'], .45)}; border-radius: {card_r}px;
}}
#veioEmptyStateIcon {{ color: {t['muted']}; font-size: {fs['title']}px; background: transparent; }}
#veioEmptyStateTitle {{ color: {t['text']}; font-weight: 600; font-size: {fs['title-sm']}px; background: transparent; }}
#veioEmptyStateMessage {{ color: {t['text_secondary']}; background: transparent; }}
#veioErrorState {{ background-color: {_rgba(t['danger'], .14)}; border: 1px solid {_rgba(t['danger'], .5)}; border-radius: {card_r}px; }}
#veioLoadingState {{
    background-color: {_rgba(t['surface'], .35)};
    border: 1px solid {_rgba(t['border'], .45)}; border-radius: {card_r}px;
}}
#veioLoadingMessage {{ color: {t['text_secondary']}; background: transparent; }}
#veioLoadingProgress {{ color: {t['muted']}; background: transparent; }}
#veioMetricCard {{
    background-color: {_rgba(t['surface'], .58)};
    border: 1px solid {_rgba(t['border'], .55)}; border-radius: {card_r}px;
}}
#veioMetricCard:hover {{ background-color: {_rgba(t['surface_alt'], .75)}; border-color: {_rgba(t['accent'], .6)}; }}
#veioMetricTitle {{ color: {t['muted']}; background: transparent; }}
#veioMetricValue {{ color: {t['text']}; font-size: {fs['title']}px; font-weight: 700; background: transparent; }}
#veioMetricDetail {{ color: {t['muted']}; background: transparent; }}
#veioInfoCard {{
    background-color: {_rgba(t['surface'], .50)};
    border: 1px solid {_rgba(t['border'], .50)}; border-radius: {card_r}px;
}}
#veioInfoCardTitle {{ color: {t['text']}; font-weight: 600; font-size: {fs['title-sm']}px; background: transparent; }}
#veioInfoCardBody {{ color: {t['text_secondary']}; background: transparent; }}
#veioListRow {{
    background-color: {_rgba(t['surface'], .42)};
    border: 1px solid {_rgba(t['border'], .45)}; border-radius: {card_r}px;
}}
#veioListRow:hover {{ background-color: {t['hover']}; border-color: {_rgba(t['accent'], .55)}; }}
#veioListRowTitle {{ color: {t['text']}; background: transparent; }}
#veioListRowSubtitle {{ color: {t['text_secondary']}; background: transparent; }}
#veioSegmentedControl {{
    background-color: {_rgba(t['surface'], .45)};
    border: 1px solid {_rgba(t['border'], .5)}; border-radius: {card_r}px;
}}
#veioSegment {{ background: transparent; border: none; border-radius: {chip_r}px; color: {t['text_secondary']}; padding: 5px {sp['lg']}px; }}
#veioSegment:checked {{ background-color: {t['accent_dim']}; color: {t['accent']}; font-weight: 600; }}
#veioProgressMeter {{
    background-color: {_rgba(t['surface'], .42)};
    border: 1px solid {_rgba(t['border'], .45)}; border-radius: {card_r}px;
}}
#veioProgressTitle {{ color: {t['text_secondary']}; background: transparent; }}
#veioProgressBar {{ background-color: {_rgba(t['surface_alt'], .8)}; border: 1px solid {_rgba(t['border'], .5)}; border-radius: {chip_r}px; }}
#veioProgressDetail {{ color: {t['muted']}; background: transparent; }}
#veioCopyableValue {{
    background-color: {_rgba(t['surface'], .45)};
    border: 1px solid {_rgba(t['border'], .5)}; border-radius: {card_r}px;
}}
#veioCopyableText {{ color: {t['text']}; font-size: {fs['body']}px; background: transparent; }}
#veioDisclosureCard {{
    background-color: {_rgba(t['surface'], .48)};
    border: 1px solid {_rgba(t['border'], .5)}; border-radius: {card_r}px;
}}
#veioDisclosureHeader {{ color: {t['text']}; font-weight: 600; background: transparent; border: none; text-align: {side}; }}
#veioDisclosureBody {{ color: {t['text_secondary']}; background: transparent; }}
#veioFieldRow {{ background: transparent; border: none; }}
#veioFieldLabel {{ color: {t['text']}; background: transparent; }}
#veioFieldHint {{ color: {t['muted']}; background: transparent; }}
#veioFieldError {{ color: {t['danger']}; background: transparent; }}
#veioScrollableChipGroup {{ background: transparent; border: none; }}
#veioResponsiveGrid {{ background: transparent; border: none; }}
# Frost pages (system 29) - forms and search --------------------------------
#veioDynamicForm {{
    background-color: {_rgba(t['surface'], .45)};
    border: 1px solid {_rgba(t['border'], .5)}; border-radius: {card_r}px;
}}
#veioFormSectionDescription {{ color: {t['muted']}; background: transparent; }}
#veioFormDialog {{
    background-color: {_rgba(t['surface'], .60)};
    border: 1px solid {_rgba(t['border'], .55)}; border-radius: {card_r}px;
}}
#veioFormDialogError {{ color: {t['danger']}; background-color: {_rgba(t['danger'], .12)}; border: 1px solid {_rgba(t['danger'], .5)}; border-radius: {chip_r}px; padding: 6px {sp['lg']}px; }}
#veioFormWizard {{
    background-color: {_rgba(t['surface'], .5)};
    border: 1px solid {_rgba(t['border'], .5)}; border-radius: {card_r}px;
}}
#veioWizardStepTitle {{ color: {t['text']}; font-weight: 600; font-size: {fs['title-sm']}px; background: transparent; }}
#veioSearchResults {{
    background-color: {_rgba(t['surface'], .45)};
    border: 1px solid {_rgba(t['border'], .5)}; border-radius: {card_r}px;
}}
# Frost pages (system 29) - shared widgets from main -----------------------
#controlHud {{
    background-color: {_rgba(t['surface'], .55)};
    border: 1px solid {_rgba(t['border'], .55)}; border-radius: {card_r}px;
}}
#controlHudTitle {{ color: {t['text']}; font-weight: 600; font-size: {fs['title-sm']}px; background: transparent; }}
#controlHudLine {{ color: {t['text_secondary']}; background: transparent; }}
#heroOrb {{ background: transparent; border: none; }}
#stateBanner {{ background-color: {_rgba(t['surface_alt'], .62)}; border: 1px solid {_rgba(t['border'], .58)}; border-radius: {chip_r}px; }}
#stateBannerIcon {{ color: {t['muted']}; background: transparent; }}
#stateBannerTitle {{ color: {t['text']}; font-weight: 600; font-size: {fs['title-sm']}px; background: transparent; }}
#stateBannerMessage {{ color: {t['text_secondary']}; background: transparent; }}
#stateBannerClose {{ background: transparent; border: none; color: {t['muted']}; }}
#stateBannerClose:hover {{ color: {t['text']}; }}
# Frost pages (system 29) - navigation -------------------------------------
#veioNavigationRailItem {{ background: transparent; border: none; border-radius: {chip_r}px; color: {t['text_secondary']}; padding: 7px {sp['lg']}px; text-align: {side}; }}
#veioNavigationRailItem:checked {{ background-color: {t['accent_dim']}; color: {t['accent']}; font-weight: 600; }}
#veioNavigationRailItem:hover {{ background-color: {t['hover']}; color: {t['text']}; }}
#veioBreadcrumbBar {{ background: transparent; border: none; }}
#veioBreadcrumbSeparator {{ color: {t['muted']}; background: transparent; }}
#veioBreadcrumbItem {{ color: {t['text_secondary']}; background: transparent; }}
#veioNavigationGroup {{
    background-color: {_rgba(t['surface'], .42)};
    border: 1px solid {_rgba(t['border'], .48)}; border-radius: {card_r}px;
}}
#veioNavigationGroupHeader {{ color: {t['text']}; font-weight: 600; font-size: {fs['title-sm']}px; background: transparent; }}
#veioNavigationGroupBody {{ background: transparent; border: none; }}
# Frost pages (system 29) - dock panels ------------------------------------
#veioPanelHeader {{
    background-color: {_rgba(t['surface'], .55)};
    border: 1px solid {_rgba(t['border'], .55)}; border-radius: {card_r}px;
}}
#veioPanelTitle {{ color: {t['text']}; font-weight: 600; font-size: {fs['title-sm']}px; background: transparent; }}
#veioPanelCollapse, #veioPanelClose {{ background: transparent; border: none; color: {t['muted']}; padding: 2px 6px; }}
#veioPanelCollapse:hover, #veioPanelClose:hover {{ color: {t['text']}; background-color: {t['hover']}; border-radius: {chip_r}px; }}
#veioPanelBody {{ background: transparent; border: none; }}
# Frost pages (system 29) - workspace shell --------------------------------
#veioWorkspaceShell {{
    background-color: {_rgba(t['surface'], .40)};
    border: 1px solid {_rgba(t['border'], .45)}; border-radius: {card_r}px;
}}
#veioWorkspaceSidebar {{
    background-color: {_rgba(t['surface'], .48)};
    border: 1px solid {_rgba(t['border'], .5)}; border-radius: {card_r}px;
}}
#veioWorkspaceHeader {{
    background-color: {_rgba(t['surface'], .5)};
    border: 1px solid {_rgba(t['border'], .5)}; border-radius: {card_r}px;
}}
#veioWorkspaceTitle {{ color: {t['text']}; font-weight: 600; font-size: {fs['title-sm']}px; background: transparent; }}
#veioWorkspaceSubtitle {{ color: {t['text_secondary']}; background: transparent; }}
#veioWorkspaceTabBar {{ background: transparent; border: none; }}
#veioWorkspaceTabs {{ background: transparent; border: none; }}
#veioWorkspaceStatusBar {{
    background-color: {_rgba(t['surface'], .5)};
    border: 1px solid {_rgba(t['border'], .5)}; border-radius: {card_r}px;
}}
#veioWorkspaceStatusMessage {{ color: {t['text_secondary']}; background: transparent; }}
#veioWorkspaceStatusContext {{ color: {t['muted']}; background: transparent; }}
# Frost pages (system 29) - settings ---------------------------------------
#veioSettingsPage {{
    background-color: {_rgba(t['surface'], .38)};
    border: 1px solid {_rgba(t['border'], .45)}; border-radius: {card_r}px;
}}
#veioSettingsCategories {{ background: transparent; border: none; }}
#veioSettingsCategoryTitle {{ color: {t['text']}; font-weight: 600; font-size: {fs['title-sm']}px; background: transparent; }}
#veioSettingRow {{
    background-color: {_rgba(t['surface'], .48)};
    border: 1px solid {_rgba(t['border'], .5)}; border-radius: {card_r}px;
}}
#veioSettingRow:hover {{ background-color: {_rgba(t['surface_alt'], .7)}; }}
#veioSettingTitle {{ color: {t['text']}; background: transparent; }}
#veioSettingDescription {{ color: {t['text_secondary']}; background: transparent; }}
#veioSettingsResetSummary {{ color: {t['muted']}; background: transparent; }}
# Frost pages (system 29) - notifications ----------------------------------
#veioNotificationCenter {{
    background-color: {_rgba(t['surface'], .5)};
    border: 1px solid {_rgba(t['border'], .5)}; border-radius: {card_r}px;
}}
#veioNotificationBell {{ background: transparent; border: none; }}
#veioNotificationCount {{ color: {t['on_accent']}; background-color: {t['accent']}; border-radius: 9px; font-size: 10px; font-weight: 700; }}
#veioNotificationCard {{
    background-color: {_rgba(t['surface'], .52)};
    border: 1px solid {_rgba(t['border'], .52)}; border-radius: {card_r}px;
}}
#veioNotificationCard:hover {{ border-color: {_rgba(t['accent'], .55)}; }}
#veioNotificationTitle {{ color: {t['text']}; font-weight: 600; font-size: {fs['title-sm']}px; background: transparent; }}
#veioNotificationBody {{ color: {t['text_secondary']}; background: transparent; }}
#veioNotificationSource {{ color: {t['muted']}; background: transparent; }}
#veioNotificationRead {{ color: {t['muted']}; background: transparent; }}
# Frost pages (system 29) - overlays ---------------------------------------
#veioToastCenter {{ background: transparent; border: none; }}
#veioToastCard {{ background-color: {_rgba(t['surface_alt'], .92)}; border: 1px solid {_rgba(t['border'], .7)}; border-radius: {card_r}px; }}
#veioToastTitle {{ color: {t['text']}; font-weight: 600; font-size: {fs['title-sm']}px; background: transparent; }}
#veioToastMessage {{ color: {t['text_secondary']}; background: transparent; }}
#veioToastDismiss {{ background: transparent; border: none; color: {t['muted']}; }}
#veioToastDismiss:hover {{ color: {t['text']}; }}
#veioConfirmDialog {{
    background-color: {_rgba(t['surface'], .85)};
    border: 1px solid {_rgba(t['border'], .6)}; border-radius: {card_r}px;
}}
#veioDialogTitle {{ color: {t['text']}; font-weight: 600; font-size: {fs['title-sm']}px; background: transparent; }}
#veioDialogMessage {{ color: {t['text_secondary']}; background: transparent; }}
#veioDialogDetails {{ color: {t['muted']}; background: transparent; }}
#veioConfirmAction {{ background-color: {t['accent']}; color: {t['on_accent']}; border: none; border-radius: {chip_r}px; padding: 7px {sp['lg']}px; font-weight: 700; }}
#veioConfirmAction:hover {{ background-color: {t['accent_strong']}; }}
#veioProgressDialog {{
    background-color: {_rgba(t['surface'], .85)};
    border: 1px solid {_rgba(t['border'], .6)}; border-radius: {card_r}px;
}}
#veioBusyOverlay {{ background-color: {_rgba(t['bg'], .72)}; border: none; }}
#veioBusyOverlayMessage {{ color: {t['text_secondary']}; background: transparent; }}
# Frost pages (system 29) - selected pages ---------------------------------
#commandRow {{ background: transparent; border: none; border-radius: {chip_r}px; color: {t['text']}; padding: 6px {sp['lg']}px; text-align: {side}; }}
#commandRow:selected {{ background-color: {t['selected']}; }}
#appsCenterTabs {{ background: transparent; border: none; }}
#appsCenterTabs QTabBar::tab {{
    background: transparent; color: {t['text_secondary']};
    padding: 8px 13px; margin: 3px; border-radius: {chip_r}px;
}}
#appsCenterTabs QTabBar::tab:selected {{
    color: {t['on_accent']}; background-color: {t['accent']};
}}
#appsCenterTabs QTabWidget::pane {{ border: none; }}
#archiveIntro {{ color: {t['muted']}; background: transparent; }}
#archiveIndexContentCheckbox {{ background: transparent; border: none; }}
#archiveRemoveButton {{ color: {t['danger']}; background: transparent; border: 1px solid {_rgba(t['danger'], .5)}; border-radius: {chip_r}px; padding: 4px {sp['lg']}px; }}
#archiveRemoveButton:hover {{ background-color: {_rgba(t['danger'], .16)}; }}
#artifactPreviewDialog {{
    background-color: {_rgba(t['surface'], .8)};
    border: 1px solid {_rgba(t['border'], .6)}; border-radius: {card_r}px;
}}
#artifactPreviewList {{
    background-color: {_rgba(t['surface'], .45)};
    border: 1px solid {_rgba(t['border'], .5)}; border-radius: {card_r}px;
}}
#artifactPreviewStatus {{ color: {t['muted']}; background: transparent; }}
# Frost pages (system 29) - retention review panel (system 49) -------------
#retentionReviewCard {{
    background-color: {_rgba(t['surface'], .5)};
    border: 1px solid {_rgba(t['border'], .52)}; border-radius: {card_r}px;
}}
#retentionReviewPanel {{ background: transparent; border: none; }}
#retentionReviewTitle {{ color: {t['text']}; font-weight: 600; font-size: {fs['title-sm']}px; background: transparent; }}
#retentionReviewIntro {{ color: {t['text_secondary']}; background: transparent; }}
#retentionReviewSearch {{
    background-color: {_rgba(t['surface'], .45)};
    border: 1px solid {_rgba(t['border'], .5)}; border-radius: {card_r}px;
}}
#retentionReviewResults {{
    background-color: {_rgba(t['surface'], .42)};
    border: 1px solid {_rgba(t['border'], .48)}; border-radius: {card_r}px;
}}
#retentionReviewCandidates {{
    background-color: {_rgba(t['surface'], .42)};
    border: 1px solid {_rgba(t['border'], .48)}; border-radius: {card_r}px;
}}
#retentionReviewStatus {{ color: {t['muted']}; background-color: {_rgba(t['surface_alt'], .62)}; border: 1px solid {_rgba(t['border'], .70)}; border-radius: 12px; padding: 4px 10px; }}
#retentionReviewHistory {{
    background-color: {_rgba(t['surface'], .42)};
    border: 1px solid {_rgba(t['border'], .48)}; border-radius: {card_r}px;
}}
#retentionReviewDecide {{ background-color: {t['accent']}; color: {t['on_accent']}; border: none; border-radius: {chip_r}px; padding: 7px {sp['lg']}px; font-weight: 700; }}
#retentionReviewDecide:hover {{ background-color: {t['accent_strong']}; }}
#retentionReviewDecide:disabled {{ background-color: {t['accent_dim']}; color: {t['muted']}; }}
# Frost pages (system 29) - decision simulator panel (system 39) -----------
#decisionSimulatorPanel {{ background: transparent; border: none; }}
#decisionSimulatorTitle {{ color: {t['text']}; font-weight: 600; font-size: {fs['title-sm']}px; background: transparent; }}
#decisionSimulatorIntro {{ color: {t['text_secondary']}; background: transparent; }}
#decisionSimulatorCard {{
    background-color: {_rgba(t['surface'], .5)};
    border: 1px solid {_rgba(t['border'], .52)}; border-radius: {card_r}px;
}}
#decisionSimulatorCriteria {{
    background-color: {_rgba(t['surface'], .42)};
    border: 1px solid {_rgba(t['border'], .48)}; border-radius: {card_r}px;
}}
#decisionSimulatorScenarios {{
    background-color: {_rgba(t['surface'], .42)};
    border: 1px solid {_rgba(t['border'], .48)}; border-radius: {card_r}px;
}}
#decisionSimulatorDecisions {{
    background-color: {_rgba(t['surface'], .42)};
    border: 1px solid {_rgba(t['border'], .48)}; border-radius: {card_r}px;
}}
#decisionSimulatorStatus {{ color: {t['muted']}; background-color: {_rgba(t['surface_alt'], .62)}; border: 1px solid {_rgba(t['border'], .70)}; border-radius: 12px; padding: 4px 10px; }}
#decisionSimulatorRun {{ background-color: {t['accent']}; color: {t['on_accent']}; border: none; border-radius: {chip_r}px; padding: 7px {sp['lg']}px; font-weight: 700; }}
#decisionSimulatorRun:hover {{ background-color: {t['accent_strong']}; }}
#decisionSimulatorScore {{ color: {t['muted']}; background: transparent; }}
#decisionSimulatorRisks {{ color: {t['muted']}; background: transparent; }}
# Frost pages (system 29) - local data analysis (system 16) ----------------
#localDataAnalysisSection {{ background: transparent; border: none; }}
#dataAnalysisPathInput {{
    background-color: {_rgba(t['surface'], .45)};
    border: 1px solid {_rgba(t['border'], .5)}; border-radius: {chip_r}px;
    color: {t['text']}; font-size: {fs['body']}px; padding: 4px 8px;
}}
#dataAnalysisGroupColumn {{
    background-color: {_rgba(t['surface'], .45)};
    border: 1px solid {_rgba(t['border'], .5)}; border-radius: {chip_r}px;
    color: {t['text']}; font-size: {fs['body']}px; padding: 4px 8px;
}}
#dataAnalysisBrowseButton {{
    background-color: {_rgba(t['accent_dim'], .70)}; color: {t['accent']};
    border: 1px solid {_rgba(t['accent'], .55)}; border-radius: {chip_r}px;
    padding: 6px {sp['lg']}px; font-size: {fs['body']}px;
}}
#dataAnalysisBrowseButton:hover {{ background-color: {_rgba(t['accent'], .32)}; }}
#dataAnalysisOutput {{
    background-color: {_rgba(t['surface'], .42)};
    border: 1px solid {_rgba(t['border'], .48)}; border-radius: {card_r}px;
    color: {t['text']};
}}

#appDescription {{ color: {_rgba(t['text'], .75)}; font-size: {fs['body']}px; }}
#appFilter {{
    background-color: {_rgba(t['surface'], .45)};
    border: 1px solid {_rgba(t['border'], .5)}; border-radius: {chip_r}px;
    color: {t['text']}; font-size: {fs['body']}px; padding: 4px 8px;
}}
#appGlyph {{ color: {t['accent']}; font-size: {fs['title']}px; }}
#appMeta {{ color: {_rgba(t['text'], .68)}; font-size: {fs['body']}px; }}
#appName {{ color: {t['text']}; font-size: {fs['body']}px; font-weight: 600; }}
#appPlus {{
    background-color: {_rgba(t['accent_dim'], .70)}; color: {t['accent']};
    border: 1px solid {_rgba(t['accent'], .55)}; border-radius: {chip_r}px;
    padding: 5px {sp['lg']}px; font-size: {fs['body']}px;
}}
#appPlus:hover {{ background-color: {_rgba(t['accent'], .32)}; }}
#appSearch {{
    background-color: {_rgba(t['surface'], .45)};
    border: 1px solid {_rgba(t['border'], .5)}; border-radius: {chip_r}px;
    color: {t['text']}; font-size: {fs['body']}px; padding: 4px 8px;
}}
#appSecondary {{
    background-color: {_rgba(t['accent_dim'], .70)}; color: {t['accent']};
    border: 1px solid {_rgba(t['accent'], .55)}; border-radius: {chip_r}px;
    padding: 5px {sp['lg']}px; font-size: {fs['body']}px;
}}
#appSecondary:hover {{ background-color: {_rgba(t['accent'], .32)}; }}
#appTile {{
    background-color: {_rgba(t['surface'], .45)};
    border: 1px solid {_rgba(t['border'], .5)}; border-radius: {card_r}px;
}}
#appTile[connected="true"] {{
    background-color: {_rgba(t['accent_dim'], .28)};
    border: 1px solid {_rgba(t['accent'], .65)}; border-radius: {card_r}px;
}}
#appsHint {{ color: {_rgba(t['text'], .62)}; font-size: {fs['body']}px; }}
#appsTitle {{ color: {t['text']}; font-size: {fs['title']}px; font-weight: 700; }}
#oauthClientId {{
    background-color: {_rgba(t['surface'], .45)};
    border: 1px solid {_rgba(t['border'], .5)}; border-radius: {chip_r}px;
    color: {t['text']}; font-size: {fs['body']}px; padding: 4px 8px;
}}
#oauthClientSecret {{
    background-color: {_rgba(t['surface'], .45)};
    border: 1px solid {_rgba(t['border'], .5)}; border-radius: {chip_r}px;
    color: {t['text']}; font-size: {fs['body']}px; padding: 4px 8px;
}}
#oauthContinue {{
    background-color: {_rgba(t['surface'], .45)};
    border: 1px solid {_rgba(t['border'], .5)}; border-radius: {chip_r}px;
    color: {t['text']}; font-size: {fs['body']}px; padding: 4px 8px;
}}
#oauthProgress {{
    background-color: {_rgba(t['surface'], .45)};
    border: 1px solid {_rgba(t['border'], .5)}; border-radius: {chip_r}px;
    color: {t['text']}; font-size: {fs['body']}px; padding: 4px 8px;
}}
#oauthScopes {{
    background-color: {_rgba(t['surface'], .45)};
    border: 1px solid {_rgba(t['border'], .5)}; border-radius: {chip_r}px;
    color: {t['text']}; font-size: {fs['body']}px; padding: 4px 8px;
}}
#secretInput {{
    background-color: {_rgba(t['surface'], .45)};
    border: 1px solid {_rgba(t['border'], .5)}; border-radius: {chip_r}px;
    color: {t['text']}; font-size: {fs['body']}px; padding: 4px 8px;
}}
#veioAppsCenter {{ background-color: {_rgba(t['surface'], .30)}; color: {t['text']}; }}
"""


def rail_glass_qss(name: str = "dark", accent: str | None = None,
                   opacity: int = 72, blur: int = 40) -> str:
    """Restyle only the side rail; backdrop blur is provided by luna_design.blur."""
    t = build_theme(name, accent)
    alpha = max(30, min(100, int(opacity))) / 100.0
    edge = .12 + max(0, min(100, int(blur))) / 1000.0
    return (
        "QFrame#dashboardRail {"
        f"background-color: {_rgba(t['bg_elevated'], alpha)};"
        f"border: 1px solid {_rgba(t['border'], edge)};"
        "border-radius: 20px; }"
    )
