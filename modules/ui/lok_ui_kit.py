"""LUNA Frost UI kit: pure-Python helpers for the desktop chat front end.

Nothing in this module imports Qt, so everything here can be unit-tested
without a display. main.py owns the widgets; this file owns the *look*:
palette, style sheets, message HTML, simple Markdown, greeting text and
the date-grouped sidebar model.

The design follows what the major AI chat apps (ChatGPT, Claude, Gemini,
Copilot) have in common:
  * bright ice-glass surfaces with pale cyan bloom and soft turquoise highlights
  * chat workspace: new chat, search, history grouped by date, pinned first
  * one centred conversation column with a rounded composer
  * empty state: greeting + suggestion chips
  * frosted user and assistant message cards with clear hierarchy
  * action row under replies (copy / listen / regenerate)
  * code blocks with a header bar and a copy button
  * Markdown in replies, per-paragraph RTL/LTR direction
  * a typing indicator while waiting for the model
"""
from lok_brand import brandify
import html
import base64
from pathlib import Path
import re
from datetime import datetime
from urllib.parse import quote

THEME_PRESETS = {
    # LUNA Frost: midnight navy surfaces with medium-transparency cyan glass.
    # Kept as the default preset because the approved desktop identity is LUNA Frost.
    'frost': {
        'bg': '#071521', 'sidebar': '#091B29', 'surface': '#10283A',
        'surface_alt': '#0B2030', 'hover': '#17384B', 'border': '#28556A',
        'text': '#E8F8FF', 'muted': '#91B0BF', 'accent': '#53DDF5',
        'accent_dim': '#287F96', 'code_bg': '#06111B', 'code_head': '#103044',
        'danger': '#FF8194', 'warn': '#FFD58A', 'ok': '#72E5C1',
        'glass': 'rgba(10,29,44,0.70)', 'glass_strong': 'rgba(13,35,52,0.88)',
        'glass_soft': 'rgba(7,21,33,0.66)', 'selection': 'rgba(83,221,245,0.15)',
        'scroll': '#28566B',
    },
    # Explicit dark alias is retained for old saved settings and existing commands.
    'dark': {
        'bg': '#071521', 'sidebar': '#091B29', 'surface': '#10283A',
        'surface_alt': '#0B2030', 'hover': '#17384B', 'border': '#28556A',
        'text': '#E8F8FF', 'muted': '#91B0BF', 'accent': '#53DDF5',
        'accent_dim': '#287F96', 'code_bg': '#06111B', 'code_head': '#103044',
        'danger': '#FF8194', 'warn': '#FFD58A', 'ok': '#72E5C1',
        'glass': 'rgba(10,29,44,0.70)', 'glass_strong': 'rgba(13,35,52,0.88)',
        'glass_soft': 'rgba(7,21,33,0.66)', 'selection': 'rgba(83,221,245,0.15)',
        'scroll': '#28566B',
    },
    'blue': {
        'bg': '#EAF5FC', 'sidebar': '#F3FAFF', 'surface': '#FFFFFF',
        'surface_alt': '#EFF7FC', 'hover': '#DFEFF9', 'border': '#C7DFEF',
        'text': '#15364B', 'muted': '#668398', 'accent': '#298FD0',
        'accent_dim': '#8CC9ED', 'code_bg': '#E8F2F8', 'code_head': '#D9EAF4',
        'danger': '#C84E66', 'warn': '#9B6B1F', 'ok': '#19846E',
        'glass': 'rgba(255,255,255,0.70)', 'glass_strong': 'rgba(255,255,255,0.92)',
        'glass_soft': 'rgba(224,242,252,0.76)', 'selection': 'rgba(41,143,208,0.13)',
        'scroll': '#BCD8E8',
    },
    'light': {
        'bg': '#F4F7FA', 'sidebar': '#FFFFFF', 'surface': '#FFFFFF',
        'surface_alt': '#F5F7FA', 'hover': '#E9EEF3', 'border': '#DDE4EA',
        'text': '#223342', 'muted': '#718191', 'accent': '#368DA8',
        'accent_dim': '#A6D5E2', 'code_bg': '#EDF1F5', 'code_head': '#E1E8EF',
        'danger': '#C84E66', 'warn': '#9B6B1F', 'ok': '#19846E',
        'glass': 'rgba(255,255,255,0.76)', 'glass_strong': 'rgba(255,255,255,0.95)',
        'glass_soft': 'rgba(241,246,250,0.82)', 'selection': 'rgba(54,141,168,0.12)',
        'scroll': '#CBD6DF',
    },
}

PALETTE = dict(THEME_PRESETS['frost'])
# Public default theme for callers such as main.py; keep it aligned with this UI kit.\nDEFAULT_THEME = 'frost' if 'frost' in THEME_PRESETS else next(iter(THEME_PRESETS), 'dark')\nUSER_SENDERS = ('أنت', 'أنت (صوت)')
DEFAULT_HINT = 'قد تخطئ LUNA أحياناً. راجع النتائج المهمة.'
EMPTY_TITLE = 'محادثة جديدة'

# (label shown on the chip, text placed in the input box)
SUGGESTIONS = [
    ('📋  إحاطة بمهامي', 'إحاطة'),
    ('🧰  اعرض أوامر الميزات', 'اعرض أوامر الميزات'),
    ('⏰  ذكّرني بموعد', 'ذكرني أراجع المهام الساعة 8'),
    ('💻  ساعدني في كود', 'ساعدني أكتب كود بايثون '),
]

_SENDER_COLORS = {
    'خطأ': 'danger',
    'نظام الأمان': 'warn',
    'الذاكرة': 'warn',
    'الصوت': 'warn',
}


def _tpl(template):
    'Replace @token@ placeholders with the active palette colours.'
    for key, value in PALETTE.items():
        template = template.replace('@' + key + '@', value)
    return template


def _build_stylesheets():
    global WINDOW_QSS, MENU_QSS
    WINDOW_QSS = _tpl(r'''
QWidget { background:@bg@; color:@text@; font-family:'Segoe UI Variable','Segoe UI','Inter',Arial; font-size:14px; }
QLabel { background:transparent; }
QToolTip { background:@surface@; color:@text@; border:1px solid @accent_dim@; padding:8px 12px; border-radius:10px; }
QDialog, QMessageBox { background:@bg@; color:@text@; }
QFrame { background:@glass@; border:1px solid @border@; border-radius:16px; }
QLineEdit,QTextEdit,QPlainTextEdit,QComboBox,QSpinBox,QDoubleSpinBox,QDateEdit,QTimeEdit {
  background:@glass_strong@; border:1px solid @border@; border-radius:13px;
  padding:9px 12px; color:@text@; selection-background-color:@accent_dim@;
}
QLineEdit:focus,QTextEdit:focus,QPlainTextEdit:focus,QComboBox:focus,QSpinBox:focus,QDoubleSpinBox:focus,QDateEdit:focus,QTimeEdit:focus {
  border:1px solid @accent@; background:@surface@;
}
QTextBrowser { border:0; background:transparent; selection-background-color:@accent_dim@; }
QPushButton,QToolButton {
  background:@surface@; border:1px solid @border@; border-radius:13px;
  padding:9px 14px; color:@text@; font-weight:600;
}
QPushButton:hover,QToolButton:hover { background:@hover@; border-color:@accent_dim@; }
QPushButton:pressed,QToolButton:pressed { background:@accent_dim@; }
QPushButton:disabled,QToolButton:disabled { color:@muted@; background:@surface_alt@; border-color:@border@; }
QPushButton[role="danger"] { background:rgba(255,129,148,0.12); color:@danger@; border:1px solid rgba(255,129,148,0.38); }
QPushButton[role="danger"]:hover { background:rgba(255,129,148,0.20); border-color:@danger@; }
QToolButton::menu-indicator { width:8px; }
QListWidget { background:@glass_strong@; border:1px solid @border@; border-radius:15px; padding:6px; outline:0; }
QListWidget::item { padding:10px 12px; border-radius:10px; color:@text@; }
QListWidget::item:hover { background:@hover@; }
QListWidget::item:selected { background:@selection@; color:@text@; border:1px solid @accent_dim@; }
QScrollArea { border:0; background:transparent; }
QScrollArea > QWidget > QWidget { background:transparent; }
QScrollBar:vertical { background:transparent; width:9px; margin:3px; }
QScrollBar::handle:vertical { background:@scroll@; border-radius:5px; min-height:34px; }
QScrollBar::handle:vertical:hover { background:@accent_dim@; }
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical { height:0; }
QScrollBar:horizontal { background:transparent; height:9px; margin:3px; }
QScrollBar::handle:horizontal { background:@scroll@; border-radius:5px; min-width:34px; }
QScrollBar::handle:horizontal:hover { background:@accent_dim@; }
QScrollBar::add-line:horizontal,QScrollBar::sub-line:horizontal { width:0; }
QComboBox QAbstractItemView { background:@surface@; color:@text@; selection-background-color:@hover@; border:1px solid @border@; padding:5px; }
QComboBox::drop-down { border:0; width:24px; }
QCheckBox,QRadioButton { spacing:9px; color:@text@; background:transparent; }
QCheckBox::indicator,QRadioButton::indicator { width:17px; height:17px; border:1px solid @accent_dim@; background:@surface@; }
QCheckBox::indicator { border-radius:5px; }
QRadioButton::indicator { border-radius:9px; }
QCheckBox::indicator:checked,QRadioButton::indicator:checked { background:@accent@; border:1px solid @accent@; }
QTabWidget::pane { border:1px solid @border@; border-radius:16px; background:@glass@; top:-1px; }
QTabBar::tab { background:transparent; color:@muted@; padding:11px 18px; margin-right:5px; border:1px solid transparent; border-radius:11px; }
QTabBar::tab:selected { color:@text@; background:@selection@; border-color:@accent_dim@; }
QTabBar::tab:hover { color:@accent@; }
QGroupBox { border:1px solid @border@; border-radius:15px; margin-top:14px; padding:14px 10px 10px; background:@glass@; }
QGroupBox::title { subcontrol-origin:margin; right:12px; padding:0 7px; color:@accent@; }
QProgressBar { border:1px solid @border@; border-radius:8px; background:@surface_alt@; text-align:center; color:@text@; }
QProgressBar::chunk { background:@accent_dim@; border-radius:7px; }
QSplitter::handle { background:@border@; }
QSplitter::handle:hover { background:@accent_dim@; }

QFrame#topbar { background:rgba(7,21,33,0.82); border:0; border-bottom:1px solid rgba(83,221,245,0.18); }
QLabel#brand { font-size:18px; font-weight:850; letter-spacing:2px; color:@accent@; }
QLabel#modelChip { color:@accent@; background:@selection@; border:1px solid @border@; border-radius:12px; padding:4px 11px; font-size:12px; }
QLabel#status { color:@muted@; font-size:11px; letter-spacing:0.4px; }
QPushButton#topIcon { background:transparent; border:1px solid transparent; border-radius:11px; font-size:20px; padding:4px 10px; }
QPushButton#topIcon:hover { background:@hover@; border-color:@border@; }
QPushButton#topIcon::menu-indicator { image:none; width:0; }

QFrame#sidebar { background:rgba(250,254,255,0.96); border:0; border-right:1px solid @border@; }
QPushButton#newChat { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 @glass_strong@,stop:1 @glass_soft@); border:1px solid @accent_dim@; border-radius:14px; padding:11px 14px; font-weight:700; text-align:right; }
QPushButton#newChat:hover { background:@hover@; border-color:@accent@; }
QLineEdit#chatSearch { background:@glass_strong@; border:1px solid @border@; border-radius:12px; padding:9px 12px; }
QLineEdit#chatSearch:focus { border:1px solid @accent@; }
QListWidget#chatList { background:transparent; border:0; padding:2px 0; }
QListWidget#chatList::item { padding:11px 12px; border-radius:11px; color:@text@; }
QListWidget#chatList::item:hover { background:@selection@; }
QListWidget#chatList::item:selected { background:@selection@; color:@text@; border:1px solid @accent_dim@; }
QLabel#sideNote { color:@muted@; font-size:11px; padding:4px 5px; }

QLabel#welcomeTitle { font-size:31px; font-weight:750; color:@text@; }
QLabel#welcomeSub { color:@muted@; font-size:16px; }
QPushButton#chip { background:@glass_strong@; border:1px solid @border@; border-radius:16px; padding:15px 18px; color:@text@; text-align:right; }
QPushButton#chip:hover { background:@selection@; border-color:@accent_dim@; }
QLabel#typing { color:@accent@; font-size:13px; padding:3px 8px; }
QLabel#attachLabel { color:@muted@; font-size:12px; padding:0 8px; }
QLabel#hint { color:@muted@; font-size:11px; }
QTextEdit#composerInput { background:transparent; border:0; padding:8px 6px; font-size:15px; color:@text@; }
QTextEdit#composerInput:focus { border:0; background:transparent; }
QPushButton#iconBtn { background:transparent; border:1px solid transparent; border-radius:18px; font-size:17px; padding:0; }
QPushButton#iconBtn:hover { background:@selection@; border-color:@border@; }
QPushButton#send { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #A9F3FA,stop:1 @accent@); color:#073743; border:0; border-radius:18px; font-size:20px; font-weight:800; padding:0; }
QPushButton#send:hover { background:#C9F8FC; }
QPushButton#send:disabled { background:@surface_alt@; color:@muted@; border:1px solid @border@; }
QToolButton#providerSelector { background:@selection@; color:@text@; border:1px solid @accent_dim@; border-radius:11px; padding:5px 10px; font-weight:700; }
QToolButton#providerSelector:hover { background:@hover@; border-color:@accent@; }
QToolButton#providerSelector::menu-indicator { subcontrol-origin:padding; subcontrol-position:bottom right; }
QPushButton#chatFollowButton { background:@surface@; color:@text@; border:1px solid @accent_dim@; border-radius:13px; padding:6px 14px; font-weight:700; }
QPushButton#chatFollowButton:hover { background:@selection@; border-color:@accent@; }
QFrame#composer { background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 @surface@,stop:1 @surface_alt@); border:1px solid @border@; border-radius:25px; }
QFrame#monitor { background:rgba(255,255,255,0.72); border:0; border-top:1px solid @border@; }
QFrame#monitor QLabel { color:@muted@; font-size:11px; padding:4px 8px; }

QWidget#dashboardPage { background:qradialgradient(cx:0.52,cy:0.34,radius:1.12,fx:0.52,fy:0.34,stop:0 #12344A,stop:0.34 #0B2437,stop:0.72 #081B2A,stop:1 #06131F); }
QFrame#dashboardCanvas { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 rgba(20,55,76,0.78),stop:0.48 rgba(12,37,55,0.70),stop:1 rgba(8,27,43,0.78)); border:1px solid rgba(133,224,242,0.22); border-bottom:1px solid rgba(83,221,245,0.34); border-radius:30px; }
QFrame#dashboardRail { background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 rgba(14,39,58,0.86),stop:1 rgba(7,23,37,0.78)); border:1px solid rgba(133,224,242,0.20); border-bottom:1px solid rgba(83,221,245,0.30); border-radius:22px; }
QLabel#railLogo { color:@accent@; background:qradialgradient(cx:0.35,cy:0.30,radius:0.9,stop:0 rgba(83,221,245,0.24),stop:1 rgba(15,45,65,0.82)); border:1px solid rgba(83,221,245,0.42); border-radius:16px; font-size:22px; font-weight:900; padding:7px; }
QToolButton#railButton { background:transparent; color:#78949D; border:1px solid transparent; border-radius:14px; padding:7px; font-size:19px; min-width:42px; min-height:42px; }
QToolButton#railButton:hover { background:rgba(25,187,208,0.08); color:#079CB2; border-color:rgba(145,220,229,0.70); }
QToolButton#railButton:checked { background:rgba(25,187,208,0.14); color:#078DA3; border:1px solid rgba(25,187,208,0.30); }
QToolButton#dashboardMenuButton { background:rgba(255,255,255,0.80); color:@muted@; border:1px solid rgba(193,230,236,0.90); border-radius:13px; font-size:22px; font-weight:800; min-width:42px; min-height:40px; padding:0 8px; }
QToolButton#dashboardMenuButton:hover { background:@hover@; color:@accent@; border-color:@accent_dim@; }
QLabel#dashboardBrand { color:#9DEEFF; font-size:20px; font-weight:900; letter-spacing:3.2px; }
QLabel#dashboardEyebrow { color:#6A9AA5; font-size:9px; font-weight:850; letter-spacing:2px; }
QLabel#dashboardWelcome { color:#E9FAFF; font-size:35px; font-weight:780; }
QLabel#dashboardSubtitle { color:#9BBCC8; font-size:13px; }
QLabel#dashboardListenLabel { color:#83C8D8; font-size:10px; font-weight:850; letter-spacing:1.5px; padding-top:4px; }
QLabel#dashboardOnline { background:rgba(10,29,44,0.76); color:#91B0BF; border:1px solid rgba(83,221,245,0.18); border-radius:12px; padding:7px 12px; font-size:9px; font-weight:900; letter-spacing:1px; }
QLabel#dashboardOnline[configured="true"] { background:rgba(21,88,75,0.30); color:#72E5C1; border-color:rgba(114,229,193,0.34); }
QLabel#dashboardProvider { background:rgba(8,27,43,0.72); color:#A6DCE8; border:1px solid rgba(83,221,245,0.22); border-radius:11px; padding:6px 10px; font-size:9px; font-weight:800; letter-spacing:0.5px; }
QFrame#frostCard { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 rgba(24,61,82,0.78),stop:0.58 rgba(14,39,58,0.72),stop:1 rgba(8,28,44,0.76)); border:1px solid rgba(147,224,239,0.20); border-bottom:1px solid rgba(83,221,245,0.30); border-radius:22px; }
QFrame#frostCard:hover { border:1px solid rgba(83,221,245,0.52); background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 rgba(28,75,99,0.90),stop:1 rgba(11,37,56,0.88)); }
QLabel#cardIcon { color:#8CEBFA; background:qradialgradient(cx:0.35,cy:0.30,radius:0.9,stop:0 rgba(83,221,245,0.22),stop:1 rgba(10,37,56,0.88)); border:1px solid rgba(83,221,245,0.30); border-radius:13px; font-size:18px; font-weight:800; }
QLabel#cardEyebrow { color:#8BBBC8; font-size:9px; font-weight:850; letter-spacing:1.1px; }
QLabel#cardTitle { color:#E3F7FC; font-size:14px; font-weight:800; }
QLabel#cardDescription { color:#A0BAC5; font-size:11px; line-height:1.45; }
QLabel#cardState { background:rgba(5,19,30,0.58); color:#93B4C0; border:1px solid rgba(83,221,245,0.18); border-radius:9px; padding:4px 8px; font-size:8px; font-weight:900; letter-spacing:0.7px; }
QLabel#cardState[active="true"] { background:rgba(24,104,91,0.28); color:#72E5C1; border-color:rgba(114,229,193,0.34); }
QPushButton#cardAction { background:rgba(83,221,245,0.10); border:1px solid rgba(83,221,245,0.30); border-radius:12px; padding:9px 13px; color:#9DEEFF; font-size:11px; font-weight:800; }
QPushButton#cardAction:hover { background:rgba(83,221,245,0.19); border-color:@accent@; }
QPushButton#heroOrb { background:transparent; border:0; padding:0; }
QPushButton#heroOrb:focus { outline:0; }
QPushButton#heroListen { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #73E8F8,stop:1 #1BAFC8); color:#06232D; border:1px solid rgba(167,244,255,0.60); border-radius:16px; padding:11px 24px; font-weight:850; }
QPushButton#heroListen:hover { background:#9AF1FC; border-color:#9AF1FC; }
QPushButton#heroListen:checked { background:rgba(12,46,65,0.92); color:#A6F3FC; border:1px solid rgba(83,221,245,0.52); }
QCheckBox#dashboardSwitch { spacing:9px; font-size:11px; font-weight:750; color:#B6D6E0; }
QCheckBox#dashboardSwitch::indicator { width:38px; height:21px; border-radius:10px; background:#E4EFF1; border:1px solid #C7DFE3; }
QCheckBox#dashboardSwitch::indicator:checked { background:#45C9D8; border:1px solid #25B6C8; }
QLabel#dashboardFooter { color:#779EAD; font-size:9px; letter-spacing:0.45px; }

QWidget#workspacePage { background:transparent; }
QFrame#workspaceCanvas { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 rgba(18,48,69,0.76),stop:1 rgba(7,24,38,0.78)); border:1px solid rgba(133,224,242,0.20); border-bottom:1px solid rgba(83,221,245,0.30); border-radius:26px; }
QLabel#workspaceTitle { color:@text@; font-size:25px; font-weight:850; }
QLabel#workspaceSubtitle { color:@muted@; font-size:12px; }
QFrame#workspaceCard { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 rgba(19,52,74,0.76),stop:1 rgba(8,29,45,0.72)); border:1px solid rgba(132,219,236,0.18); border-bottom:1px solid rgba(83,221,245,0.26); border-radius:18px; }
QFrame#workspaceCard:hover { border-color:rgba(83,221,245,0.42); }
QLabel#workspaceCardTitle { color:#E4F8FC; font-size:14px; font-weight:800; }
QLabel#workspaceCardHint { color:#91B2BF; font-size:11px; }
QToolButton#railButton:checked { background:rgba(83,221,245,0.15); color:#A2F0FC; border:1px solid rgba(83,221,245,0.34); }
QFrame#suggestionCard { background:@glass_strong@; border:1px solid @border@; border-radius:18px; }

QFrame#suggestionCard:hover { border-color:@accent_dim@; background:@surface@; }
''')
    MENU_QSS = _tpl(
        "QMenu{background:@surface@;color:@text@;border:1px solid @accent_dim@;border-radius:13px;padding:7px;}"
        "QMenu::item{padding:10px 30px 10px 18px;border-radius:8px;}"
        "QMenu::item:selected{background:@selection@;color:@text@;}"
        "QMenu::separator{height:1px;background:@border@;margin:6px 10px;}"
    )


def set_theme(name='frost'):
    'Switch the complete desktop UI palette while preserving all widgets.'
    global PALETTE
    key = str(name or 'frost').strip().lower()
    if key not in THEME_PRESETS:
        key = 'frost'
    PALETTE = dict(THEME_PRESETS[key])
    _build_stylesheets()
    return WINDOW_QSS


set_theme('frost')

def composer_qss(focused=False):
    """Rounded composer frame; the border lights up while typing."""
    border = PALETTE['accent'] if focused else PALETTE['border']
    return ("QFrame#composer{background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 "
            + PALETTE['surface'] + ",stop:1 " + PALETTE['surface_alt']
            + ");border:1px solid " + border + ";border-radius:25px;}")


# ------------------------------------------------------------------
# Small helpers
# ------------------------------------------------------------------
_RTL_CHARS = re.compile(r'[\u0590-\u08FF\uFB1D-\uFDFF\uFE70-\uFEFF]')
_LTR_CHARS = re.compile(r'[A-Za-z]')
_URL = re.compile(r'https?://\S+')
_FENCED = re.compile(r'```.*?```', re.S)


def text_direction(text, default='rtl'):
    """'rtl' or 'ltr' from the dominant script of `text` (code and URLs ignored)."""
    clean = _URL.sub(' ', _FENCED.sub(' ', str(text)))
    clean = re.sub(r'`[^`]*`', ' ', clean)
    # Count words, not letters: "اشرحلي معنى closure في JavaScript" is an Arabic
    # sentence even though the English terms have more letters.
    rtl = ltr = 0
    first = None
    for word in clean.split():
        if _RTL_CHARS.search(word):
            rtl += 1
            first = first or 'rtl'
        elif _LTR_CHARS.search(word):
            ltr += 1
            first = first or 'ltr'
    if rtl == 0 and ltr == 0:
        return default
    if rtl == ltr:
        return first
    return 'rtl' if rtl > ltr else 'ltr'


def _align(direction):
    return 'right' if direction == 'rtl' else 'left'


def greeting(now=None):
    hour = (now or datetime.now()).hour
    if 5 <= hour < 12:
        return 'صباح الخير'
    if 12 <= hour < 18:
        return 'نهارك سعيد'
    return 'مساء الخير'


TYPING_FRAMES = ('LUNA بتفكّر  ●', 'LUNA بتفكّر  ● ●', 'LUNA بتفكّر  ● ● ●')


def typing_text(step):
    return TYPING_FRAMES[int(step) % len(TYPING_FRAMES)]


# ------------------------------------------------------------------
# Sidebar model: pinned first, then grouped by date
# ------------------------------------------------------------------
_TASHKEEL = re.compile(r'[\u064B-\u0652\u0640]')


def normalize_search(text):
    """Arabic-friendly lowercase form used for search matching."""
    t = _TASHKEEL.sub('', str(text or '').lower())
    for a, b in (('أ', 'ا'), ('إ', 'ا'), ('آ', 'ا'), ('ى', 'ي'), ('ة', 'ه')):
        t = t.replace(a, b)
    return t.strip()


def _parse_iso(value):
    try:
        return datetime.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None


def date_group_label(iso_value, now=None):
    now = now or datetime.now()
    when = _parse_iso(iso_value)
    if when is None:
        return 'أقدم'
    days = (now.date() - when.date()).days
    if days <= 0:
        return 'اليوم'
    if days == 1:
        return 'أمس'
    if days <= 7:
        return 'آخر 7 أيام'
    if days <= 30:
        return 'آخر 30 يومًا'
    return 'أقدم'


def _session_matches(session, query):
    if query in normalize_search(session.get('title', '')):
        return True
    for item in session.get('messages') or []:
        if query in normalize_search(item.get('message', '')):
            return True
    return False


def build_sidebar_entries(sessions, query='', active_id=None, now=None):
    """Return [('header', label) | ('chat', session), ...] for the sidebar.

    Empty chats are hidden (except the active one) so every launch does not
    pile up "new chat" rows. Search looks at titles and message text.
    """
    q = normalize_search(query)
    pinned, rest = [], []
    for s in sessions:
        is_active = s.get('id') == active_id
        if not (s.get('messages') or []) and not is_active:
            continue
        if q and not _session_matches(s, q):
            continue
        (pinned if s.get('pinned') else rest).append(s)

    def newest(s):
        return s.get('updated_at') or ''

    pinned.sort(key=newest, reverse=True)
    rest.sort(key=newest, reverse=True)
    entries = []
    if pinned:
        entries.append(('header', 'المثبتة'))
        entries.extend(('chat', s) for s in pinned)
    last = None
    for s in rest:
        label = date_group_label(s.get('updated_at'), now)
        if label != last:
            entries.append(('header', label))
            last = label
        entries.append(('chat', s))
    return entries


# ------------------------------------------------------------------
# Markdown (small, safe subset) -> HTML understood by QTextBrowser
# ------------------------------------------------------------------
_INLINE_CODE = re.compile(r'(`[^`\n]+`)')
_BOLD = re.compile(r'\*\*(.+?)\*\*')
_ITALIC = re.compile(r'(?<![\w*])\*(?!\s)([^*\n]+?)(?<!\s)\*(?![\w*])')
_HEADING = re.compile(r'^(#{1,6})\s+(.+?)\s*#*$')
_RULE = re.compile(r'^(?:-{3,}|\*{3,}|_{3,})$')
_BULLET = re.compile(r'^[-*•]\s+(.+)$')
_NUMBERED = re.compile(r'^\d{1,3}[.)]\s+(.+)$')
_QUOTE = re.compile(r'^>\s?(.*)$')
_HEADING_SIZES = {1: 21, 2: 19, 3: 17, 4: 16, 5: 15, 6: 15}


def inline_markdown(raw):
    """Escape `raw`, then apply formatting and safe local-file links."""
    raw_text = str(raw)
    links = {}
    def preserve_link(match):
        key = f"LOKYLOCALFILETOKEN{len(links)}X"
        links[key] = (html.escape(match.group(1), quote=True), html.escape(match.group(2), quote=True))
        return key
    raw_text = re.sub(r"\[\[LOKY_LINK\|([^|\]\n]{1,100})\|([^\]\n]+)\]\]", preserve_link, raw_text)

    def preserve_image(match):
        uri = match.group(1).strip()
        # مسموح بس صور محلية (file:///) بامتداد صورة؛ أي حاجة تانية تتعرض كنص عادي
        if not re.match(r"^file:///[^\s<>\"']+\.(?:png|jpe?g|webp|gif|bmp)$", uri, re.I):
            return ''
        key = f"LOKYIMAGETOKEN{len(images)}X"
        images[key] = html.escape(uri, quote=True)
        return key
    images = {}
    raw_text = re.sub(r"\[\[LOKY_IMAGE\|([^\]\n]+)\]\]", preserve_image, raw_text)
    escaped = html.escape(raw_text)
    out = []
    for i, part in enumerate(_INLINE_CODE.split(escaped)):
        if i % 2 == 1:
            out.append(
                "<span style=\"font-family:Consolas,'Cascadia Mono',monospace;"
                f"background-color:{PALETTE['code_head']};color:{PALETTE['text']};\">&nbsp;{part[1:-1]}&nbsp;</span>"
            )
        else:
            part = _BOLD.sub(r'<b>\1</b>', part)
            part = _ITALIC.sub(r'<i>\1</i>', part)
            for key, (label, url) in links.items():
                part = part.replace(key, f"<a href=\"{url}\" style=\"color:{PALETTE['accent']};text-decoration:underline;\">{label}</a>")
            for key, url in images.items():
                part = part.replace(key, f"<br><img src=\"{url}\" width=\"360\"><br>")
            out.append(part)
    return ''.join(out)


def _paragraph(raw_lines):
    raw = '\n'.join(raw_lines)
    d = text_direction(raw)
    body = '<br>'.join(inline_markdown(line) for line in raw_lines)
    return (f"<p dir='{d}' align='{_align(d)}' style='margin:6px 0;line-height:165%;"
            f"font-size:15px;color:{PALETTE['text']};'>{body}</p>")


def _heading(level, raw):
    d = text_direction(raw)
    size = _HEADING_SIZES.get(level, 15)
    return (f"<p dir='{d}' align='{_align(d)}' style='margin:16px 0 4px 0;font-size:{size}px;"
            f"font-weight:750;color:{PALETTE['text']};'>{inline_markdown(raw)}</p>")


def _list(kind, items):
    d = text_direction(' '.join(items))
    tag = 'ol' if kind == 'ol' else 'ul'
    lis = ''.join(
        f"<li dir='{d}' style='margin:3px 0;line-height:165%;font-size:15px;'>{inline_markdown(i)}</li>"
        for i in items
    )
    return f"<{tag} dir='{d}' style='margin:4px 0 8px 0;'>{lis}</{tag}>"


def _quote(raw_lines):
    raw = '\n'.join(raw_lines)
    d = text_direction(raw)
    body = '<br>'.join(inline_markdown(line) for line in raw_lines)
    return (f"<p dir='{d}' align='{_align(d)}' style='margin:6px 18px;line-height:160%;"
            f"font-size:14px;color:{PALETTE['muted']};'>{body}</p>")


def render_text_blocks(text):
    """Markdown text (no code fences) -> block-level HTML."""
    out, para, items, kind, quote_lines = [], [], [], None, []

    def flush():
        nonlocal para, items, kind, quote_lines
        if para:
            out.append(_paragraph(para))
        if items:
            out.append(_list(kind, items))
        if quote_lines:
            out.append(_quote(quote_lines))
        para, items, kind, quote_lines = [], [], None, []

    for line in str(text).split('\n'):
        s = line.strip()
        if not s:
            flush()
            continue
        m = _HEADING.match(s)
        if m:
            flush()
            out.append(_heading(len(m.group(1)), m.group(2)))
            continue
        if _RULE.match(s):
            flush()
            out.append('<hr>')
            continue
        m = _BULLET.match(s)
        if m:
            if kind != 'ul':
                flush()
                kind = 'ul'
            items.append(m.group(1))
            continue
        m = _NUMBERED.match(s)
        if m:
            if kind != 'ol':
                flush()
                kind = 'ol'
            items.append(m.group(1))
            continue
        m = _QUOTE.match(s)
        if m:
            if not quote_lines:
                flush()
            quote_lines.append(m.group(1))
            continue
        if items or quote_lines:
            flush()
        para.append(s)
    flush()
    return ''.join(out)


def code_block_html(language, code):
    """Code block with a header bar (language + copy link)."""
    code = str(code).rstrip('\n')
    encoded = quote(code, safe='')
    lang = html.escape(language or 'code')
    return (
        "<table width='100%' dir='ltr' cellspacing='0' cellpadding='9' style='margin:10px 0;'>"
        f"<tr><td bgcolor='{PALETTE['code_head']}'>"
        f"<span style='color:{PALETTE['muted']};font-size:12px;'>{lang}</span>"
        f"&nbsp;&nbsp;&nbsp;<a href='copy://code/{encoded}' "
        f"style='color:{PALETTE['accent']};text-decoration:none;font-size:12px;'>⧉ نسخ الكود</a></td></tr>"
        f"<tr><td bgcolor='{PALETTE['code_bg']}'>"
        f"<pre style=\"margin:0;white-space:pre-wrap;color:{PALETTE['text']};font-family:Consolas,'Cascadia Mono',monospace;"
        f"font-size:13px;\">{html.escape(code)}</pre></td></tr></table>"
    )


_FENCE = re.compile(r'```([\w#+.-]*)[ \t]*\n?(.*?)```', re.S)


def _segments(text):
    """Yield ('text', str) and ('code', (lang, code)); an unclosed fence runs to the end."""
    pos = 0
    for m in _FENCE.finditer(text):
        if m.start() > pos:
            yield 'text', text[pos:m.start()]
        yield 'code', (m.group(1), m.group(2))
        pos = m.end()
    rest = text[pos:]
    opening = rest.find('```')
    if opening >= 0:  # reply was cut off before the closing fence
        if rest[:opening].strip():
            yield 'text', rest[:opening]
        tail = rest[opening + 3:]
        lang_match = re.match(r'([\w#+.-]*)[ \t]*\n?', tail)
        yield 'code', (lang_match.group(1), tail[lang_match.end():])
    elif rest.strip():
        yield 'text', rest


def markdown_to_html(text):
    parts = []
    for kind, value in _segments(str(text)):
        if kind == 'text':
            parts.append(render_text_blocks(value))
        else:
            parts.append(code_block_html(value[0], value[1]))
    return ''.join(parts)


def plain_to_html(text):
    """User text: shown as typed (no Markdown), fenced code still gets a block."""
    parts = []
    for kind, value in _segments(str(text)):
        if kind == 'text':
            parts.append(html.escape(value.strip('\n')).replace('\n', '<br>'))
        else:
            parts.append(code_block_html(value[0], value[1]))
    return ''.join(parts)


# ------------------------------------------------------------------
# Whole-message HTML
# ------------------------------------------------------------------
def actions_html(index, direction, can_regen):
    links = [(f'act://copy/{index}', '⧉ نسخ'), (f'act://speak/{index}', '🔊 استماع')]
    if can_regen:
        links.append((f'act://regen/{index}', '↻ إعادة التوليد'))
    inner = ' &nbsp;&nbsp;·&nbsp;&nbsp; '.join(
        f"<a href='{href}' style='color:{PALETTE['muted']};text-decoration:none;font-size:12px;'>{label}</a>"
        for href, label in links
    )
    return f"<p dir='{direction}' align='{_align(direction)}' style='margin:0 0 16px 0;'>{inner}</p>"


_AVATAR_OVERRIDE = {'user': None, 'loky': None, 'enabled': True}
_AVATAR_CACHE = {}


def set_avatars(user_path=None, loky_path=None, enabled=True):
    """صور دائرية مخصصة (PNG) تحل محل الافتراضية؛ None = الافتراضي. enabled=False يخفي الصور."""
    _AVATAR_OVERRIDE['user'] = user_path or None
    _AVATAR_OVERRIDE['loky'] = loky_path or None
    _AVATAR_OVERRIDE['enabled'] = bool(enabled)


def _avatar_data_uri(path):
    path = Path(path)
    key = (str(path), path.stat().st_mtime_ns)
    uri = _AVATAR_CACHE.get(key)
    if uri is None:
        uri = 'data:image/png;base64,' + base64.b64encode(path.read_bytes()).decode('ascii')
        _AVATAR_CACHE.clear()
        _AVATAR_CACHE[key] = uri
    return uri


def _chat_avatar_html(kind, size=42):
    """Embed the chat avatar (custom override first, then bundled default) as a data URI."""
    if not _AVATAR_OVERRIDE.get('enabled', True):
        return ''
    filename = 'user_avatar.png' if kind == 'user' else 'loky_avatar.png'
    custom = _AVATAR_OVERRIDE.get(kind)
    path = Path(custom) if custom else Path(__file__).resolve().parents[2] / 'assets' / 'chat_avatars' / filename
    try:
        return (f"<img src='{_avatar_data_uri(path)}' width='{size}' height='{size}' "
                f"style='width:{size}px;height:{size}px;border-radius:{size//2}px;'/>")
    except Exception:
        return "<span style='font-size:22px;'>" + ('👤' if kind == 'user' else '🤖') + '</span>'


def render_message_html(sender, message, index=None, can_regen=False):
    """HTML for one chat message.

    User: shaded block on the right. Assistant (LUNA): a Frost glass card across the
    column with an action row. Other senders (errors, safety notices,
    reminders): same as assistant plus a small coloured label.
    """
    if sender == 'LOK':
        sender = 'LOKY'
    text = str(message)
    text = brandify(text)            # اسم LUNA يظهر في كل الرسائل مع دعم الأسماء القديمة
    direction = text_direction(text)

    if sender in USER_SENDERS:
        content = plain_to_html(text)
        avatar = _chat_avatar_html('user')
        return (
            "<table width='100%' dir='ltr' cellspacing='0' cellpadding='0' style='margin-top:16px;margin-bottom:10px;'><tr>"
            "<td width='12%'>&nbsp;</td><td align='right' valign='top'>"
            f"<table dir='ltr' align='right' cellspacing='0' cellpadding='13' bgcolor='{PALETTE['surface']}' border='1' bordercolor='{PALETTE['accent_dim']}'>"
            f"<tr><td bgcolor='{PALETTE['surface']}'>"
            f"<div dir='{direction}' align='{_align(direction)}' style='line-height:160%;font-size:15px;color:{PALETTE['text']};'>"
            f"{content}</div></td></tr></table></td>"
            f"<td width='50' align='right' valign='top' style='padding-left:8px;'>{avatar}</td>"
            "</tr></table>"
        )

    label = ''
    if sender == 'LOKY':
        label = (f"<p dir='ltr' align='left' style='margin:0 0 9px 0;font-size:11px;font-weight:800;"
                 f"letter-spacing:1.5px;color:{PALETTE['accent']};'>✧ LUNA</p>")
    else:
        color = PALETTE[_SENDER_COLORS.get(sender, 'muted')]
        label = (f"<p dir='rtl' align='right' style='margin:0 0 7px 0;font-size:12px;font-weight:700;"
                 f"color:{color};'>{html.escape(brandify(sender))}</p>")
    body = markdown_to_html(text)
    actions = actions_html(index, direction, can_regen) if sender == 'LOKY' and index is not None else ''
    bottom = 2 if actions else 18
    avatar = _chat_avatar_html('loky')
    content_block = (
        f"<table width='100%' cellspacing='0' cellpadding='14' bgcolor='{PALETTE['surface_alt']}' "
        f"border='1' bordercolor='{PALETTE['border']}' style='margin-top:10px;margin-bottom:{bottom}px;'>"
        f"<tr><td bgcolor='{PALETTE['surface_alt']}'>{label}{body}</td></tr></table>{actions}"
    )
    return (
        "<table width='100%' dir='ltr' cellspacing='0' cellpadding='0' style='margin-top:4px;margin-bottom:8px;'><tr>"
        f"<td width='50' align='left' valign='top' style='padding-right:8px;'>{avatar}</td>"
        f"<td align='left' valign='top'>{content_block}</td>"
        "</tr></table>"
    )
