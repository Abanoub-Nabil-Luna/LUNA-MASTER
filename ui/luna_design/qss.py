"""Style-sheet builder for the LUNA design system.

The complete application style sheet is assembled from small, named sections
(base, controls, navigation, chat, dashboard ...). Every colour comes from a
palette produced by ``themes.build_palette`` and every size from ``tokens`` -
there are no literal colours in the templates, so all themes (dark and light)
stay consistent and re-theming is a one-line change.

Qt style sheets do not support ``backdrop-filter`` or ``box-shadow``; "frosted
glass" is therefore built from layered translucent gradients, a light top edge
and a cyan lower edge, plus ``QGraphicsDropShadowEffect`` for depth
(see ``components.elevate``).
"""
from pathlib import Path

from .tokens import token_vars

_ASSET_DIR = Path(__file__).resolve().parents[3] / 'assets' / 'ui'


def asset_url(name):
    """Forward-slash path for ``url()`` in a style sheet (empty string if absent)."""
    path = _ASSET_DIR / name
    return path.as_posix() if path.is_file() else ''


def _fill(template, values):
    for key, value in values.items():
        if isinstance(value, str):
            template = template.replace('@' + key + '@', value)
    return template


def _vars(palette):
    values = dict(token_vars())
    values.update(palette)
    mode = palette.get('mode', 'dark')
    values['chevron'] = asset_url('chevron_down_%s.png' % mode)
    values['check'] = asset_url('check_%s.png' % mode)
    values['knob_off'] = asset_url('knob_off.png')
    values['knob_on'] = asset_url('knob_on.png')
    return values


# --------------------------------------------------------------------------
# Sections
# --------------------------------------------------------------------------
BASE = r'''
QWidget { color:@text@; font-family:@font@; font-size:@fs_body@; }
QWidget#appWindow { background:qradialgradient(cx:0.50,cy:0.12,radius:1.25,fx:0.50,fy:0.08,stop:0 @ambient_core@,stop:0.42 @ambient_mid@,stop:1 @ambient_edge@); }
QStackedWidget#appPages, QWidget#appWorkspace, QWidget#chatPage, QWidget#improvementPage, QWidget#workspacePage { background:transparent; }
QDialog, QMessageBox, QInputDialog, QFileDialog { background:@bg@; color:@text@; }
QToolTip { background:@surface@; color:@text@; border:1px solid @accent_line@; padding:7px 11px; border-radius:@r_sm@; }
QFrame { background:@glass@; border:1px solid @border@; border-radius:@r_lg@; }
QLabel { background:transparent; border:0; }
QLabel[muted="true"] { color:@muted@; }
QLabel[role="caption"] { color:@muted@; font-size:@fs_caption@; }
QLabel[role="heading"] { font-size:@fs_title@; font-weight:800; color:@text@; }
QLabel[role="eyebrow"] { color:@subtle@; font-size:@fs_micro@; font-weight:800; letter-spacing:1.6px; }
'''

INPUTS = r'''
QLineEdit,QTextEdit,QPlainTextEdit,QComboBox,QSpinBox,QDoubleSpinBox,QDateEdit,QTimeEdit {
  background:@glass_strong@; border:1px solid @border@; border-radius:@r_md@;
  padding:8px 12px; color:@text@; selection-background-color:@accent_dim@; selection-color:@text@;
}
QLineEdit:hover,QComboBox:hover,QSpinBox:hover,QDoubleSpinBox:hover { border-color:@border_strong@; }
QLineEdit:focus,QTextEdit:focus,QPlainTextEdit:focus,QComboBox:focus,QSpinBox:focus,QDoubleSpinBox:focus,QDateEdit:focus,QTimeEdit:focus { border:1px solid @accent@; background:@surface@; }
QLineEdit:disabled,QTextEdit:disabled,QPlainTextEdit:disabled,QComboBox:disabled { color:@subtle@; background:@glass_soft@; }
QTextBrowser { border:0; background:transparent; selection-background-color:@accent_dim@; }
QComboBox { padding-left:30px; }
QComboBox::drop-down { subcontrol-origin:padding; subcontrol-position:center left; border:0; width:26px; background:transparent; }
QComboBox::down-arrow { image:url(@chevron@); width:12px; height:12px; }
QComboBox QAbstractItemView { background:@surface@; color:@text@; selection-background-color:@selection@; selection-color:@text@; border:1px solid @border_strong@; border-radius:@r_md@; padding:5px; outline:0; }
QComboBoxPrivateContainer { background:@surface@; border:1px solid @border_strong@; border-radius:@r_md@; }
QCheckBox,QRadioButton { spacing:9px; color:@text@; background:transparent; border:0; }
QCheckBox::indicator,QRadioButton::indicator { width:18px; height:18px; border:1px solid @border_strong@; background:@glass_strong@; }
QCheckBox::indicator { border-radius:6px; }
QRadioButton::indicator { border-radius:10px; }
QCheckBox::indicator:hover,QRadioButton::indicator:hover { border-color:@accent@; }
QCheckBox::indicator:checked { background:@accent@; border:1px solid @accent@; image:url(@check@); }
QRadioButton::indicator:checked { background:@accent@; border:5px solid @glass_strong@; }
QCheckBox:disabled,QRadioButton:disabled { color:@subtle@; }
QCheckBox[switch="true"]::indicator, QCheckBox#dashboardSwitch::indicator { width:40px; height:22px; border-radius:11px; background:@border_strong@; border:1px solid @border_strong@; image:url(@knob_off@); }
QCheckBox[switch="true"]::indicator:checked, QCheckBox#dashboardSwitch::indicator:checked { background:@accent@; border:1px solid @accent@; image:url(@knob_on@); }
QCheckBox[switch="true"]::indicator:hover, QCheckBox#dashboardSwitch::indicator:hover { border-color:@accent_strong@; }
'''

BUTTONS = r'''
QPushButton,QToolButton {
  background:@glass_raised@; border:1px solid @border@; border-top-color:@edge@; border-radius:@r_md@;
  padding:8px 14px; color:@text@; font-weight:600;
}
QPushButton:hover,QToolButton:hover { background:@hover@; border-color:@accent_dim@; }
QPushButton:pressed,QToolButton:pressed { background:@accent_soft_strong@; border-color:@accent@; }
QPushButton:focus,QToolButton:focus { border-color:@accent_dim@; }
QPushButton:disabled,QToolButton:disabled { color:@subtle@; background:@glass_soft@; border-color:@border@; }
QPushButton[role="primary"],QToolButton[role="primary"] { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 @accent_strong@,stop:1 @accent@); color:@on_accent@; border:1px solid @accent@; font-weight:800; }
QPushButton[role="primary"]:hover,QToolButton[role="primary"]:hover { background:@accent_strong@; border-color:@accent_strong@; }
QPushButton[role="primary"]:disabled { background:@glass_soft@; color:@subtle@; border-color:@border@; }
QPushButton[role="ghost"],QToolButton[role="ghost"] { background:transparent; border:1px solid transparent; }
QPushButton[role="ghost"]:hover,QToolButton[role="ghost"]:hover { background:@accent_soft@; border-color:@border@; }
QPushButton[role="danger"],QToolButton[role="danger"] { background:@danger_soft@; color:@danger@; border:1px solid @danger_line@; }
QPushButton[role="danger"]:hover,QToolButton[role="danger"]:hover { background:@danger_line@; border-color:@danger@; }
QToolButton::menu-indicator { width:8px; }
'''

COLLECTIONS = r'''
QListWidget { background:@glass_strong@; border:1px solid @border@; border-radius:@r_lg@; padding:6px; outline:0; }
QListWidget::item { padding:10px 12px; border-radius:@r_sm@; color:@text@; margin:1px 0; }
QListWidget::item:hover { background:@accent_soft@; }
QListWidget::item:selected { background:@selection@; color:@text@; border:1px solid @accent_line@; }
QScrollArea { border:0; background:transparent; }
QScrollArea > QWidget > QWidget { background:transparent; }
QScrollBar:vertical { background:transparent; width:10px; margin:3px 2px; }
QScrollBar::handle:vertical { background:@scroll@; border-radius:4px; min-height:36px; }
QScrollBar::handle:vertical:hover { background:@accent_dim@; }
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical { height:0; }
QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical { background:transparent; }
QScrollBar:horizontal { background:transparent; height:10px; margin:2px 3px; }
QScrollBar::handle:horizontal { background:@scroll@; border-radius:4px; min-width:36px; }
QScrollBar::handle:horizontal:hover { background:@accent_dim@; }
QScrollBar::add-line:horizontal,QScrollBar::sub-line:horizontal { width:0; }
QScrollBar::add-page:horizontal,QScrollBar::sub-page:horizontal { background:transparent; }
QTabWidget::pane { border:1px solid @border@; border-radius:@r_lg@; background:@glass@; top:-1px; }
QTabBar::tab { background:transparent; color:@muted@; padding:10px 18px; margin:0 3px; border:1px solid transparent; border-radius:@r_sm@; }
QTabBar::tab:selected { color:@text@; background:@selection@; border-color:@accent_line@; }
QTabBar::tab:hover:!selected { color:@accent@; background:@accent_soft@; }
QGroupBox { border:1px solid @border@; border-radius:@r_lg@; margin-top:14px; padding:16px 12px 12px; background:@glass@; }
QGroupBox::title { subcontrol-origin:margin; right:14px; padding:0 8px; color:@accent@; font-weight:700; }
QProgressBar { border:1px solid @border@; border-radius:@r_sm@; background:@glass_soft@; text-align:center; color:@text@; min-height:14px; }
QProgressBar::chunk { background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 @accent_dim@,stop:1 @accent@); border-radius:@r_xs@; }
QSplitter::handle { background:@hairline@; }
QSplitter::handle:hover { background:@accent_dim@; }
QMenu { background:@surface@; color:@text@; border:1px solid @border_strong@; border-radius:@r_md@; padding:7px; }
QMenu::item { padding:9px 28px 9px 18px; border-radius:@r_xs@; margin:1px 0; }
QMenu::item:selected { background:@selection@; color:@text@; }
QMenu::item:disabled { color:@subtle@; }
QMenu::separator { height:1px; background:@hairline@; margin:6px 10px; }
QMenu::indicator { width:16px; height:16px; }
'''

SHELL = r'''
QFrame#topbar { background:@topbar_glass@; border:0; border-bottom:1px solid @edge_accent@; border-radius:0; }
QLabel#brand { font-size:@fs_title@; font-weight:850; letter-spacing:2.4px; color:@accent@; }
QLabel#modelChip { color:@accent@; background:@accent_soft@; border:1px solid @accent_line@; border-radius:@r_md@; padding:3px 11px; font-size:@fs_small@; font-weight:600; }
QLabel#status { color:@muted@; font-size:@fs_caption@; letter-spacing:0.5px; }
QLabel#status[state="danger"] { color:@danger@; letter-spacing:1px; }
QPushButton#topIcon { background:transparent; border:1px solid transparent; border-radius:@r_md@; font-size:20px; padding:3px 10px; }
QPushButton#topIcon:hover { background:@accent_soft@; border-color:@border@; }
QPushButton#topIcon::menu-indicator { image:none; width:0; }
QFrame#monitor { background:@glass_soft@; border:0; border-top:1px solid @hairline@; border-radius:0; }
QFrame#monitor QLabel { color:@muted@; font-size:@fs_caption@; padding:3px 8px; }

QFrame#dashboardRail { background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 @panel_top@,stop:1 @panel_bottom@); border:1px solid @hairline@; border-top-color:@edge@; border-bottom-color:@edge_accent@; border-radius:@r_xl@; }
QLabel#railLogo { color:@accent_strong@; background:qradialgradient(cx:0.35,cy:0.30,radius:0.9,stop:0 @accent_soft_strong@,stop:1 @accent_soft@); border:1px solid @accent_line@; border-radius:@r_lg@; font-size:22px; font-weight:900; padding:7px; }
QToolButton#railButton { background:transparent; color:@muted@; border:1px solid transparent; border-radius:@r_md@; padding:7px; font-size:19px; min-width:42px; min-height:42px; }
QToolButton#railButton:hover { background:@accent_soft@; color:@accent_strong@; border-color:@border@; }
QToolButton#railButton:checked { background:@accent_soft_strong@; color:@accent_strong@; border:1px solid @accent_line@; border-right:3px solid @accent@; }
QToolButton#railButton:focus { border-color:@accent_dim@; }
'''

CHAT = r'''
QFrame#sidebar { background:@sidebar_glass@; border:0; border-left:1px solid @hairline@; border-right:1px solid @hairline@; border-radius:0; }
QPushButton#newChat { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 @accent_soft_strong@,stop:1 @accent_soft@); border:1px solid @accent_line@; border-radius:@r_md@; padding:10px 14px; font-weight:700; text-align:right; }
QPushButton#newChat:hover { background:@accent_soft_strong@; border-color:@accent@; }
QLineEdit#chatSearch { background:@glass_strong@; border:1px solid @border@; border-radius:@r_md@; padding:8px 12px; }
QLineEdit#chatSearch:focus { border:1px solid @accent@; }
QListWidget#chatList { background:transparent; border:0; padding:2px 0; }
QListWidget#chatList::item { padding:10px 12px; border-radius:@r_sm@; color:@text@; border:1px solid transparent; }
QListWidget#chatList::item:hover { background:@accent_soft@; }
QListWidget#chatList::item:selected { background:@selection@; color:@text@; border:1px solid @accent_line@; }
QLabel#sideNote { color:@subtle@; font-size:@fs_caption@; padding:4px 5px; }

QLabel#welcomeTitle { font-family:@font_display@; font-size:@fs_display@; font-weight:750; color:@text@; }
QLabel#welcomeSub { color:@muted@; font-size:@fs_body_lg@; }
QPushButton#chip { background:@glass_strong@; border:1px solid @border@; border-top-color:@edge@; border-radius:@r_lg@; padding:14px 18px; color:@text@; text-align:right; font-weight:600; }
QPushButton#chip:hover { background:@accent_soft_strong@; border-color:@accent_line@; }
QLabel#typing { color:@accent@; font-size:@fs_small@; padding:3px 8px; }
QLabel#attachLabel { color:@muted@; font-size:@fs_small@; padding:0 8px; }
QLabel#hint { color:@subtle@; font-size:@fs_caption@; }
QTextEdit#composerInput { background:transparent; border:0; padding:8px 6px; font-size:@fs_body_lg@; color:@text@; }
QTextEdit#composerInput:focus { border:0; background:transparent; }
QPushButton#iconBtn { background:transparent; border:1px solid transparent; border-radius:18px; font-size:17px; padding:0; }
QPushButton#iconBtn:hover { background:@accent_soft_strong@; border-color:@border@; }
QPushButton#iconBtn[active="true"] { background:@selection@; color:@accent@; border:1px solid @accent_dim@; }
QTextBrowser#chatView { background:transparent; border:0; padding:6px 4px; font-size:@fs_body_lg@; }
QPushButton#send { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 @accent_strong@,stop:1 @accent@); color:@on_accent@; border:0; border-radius:18px; font-size:20px; font-weight:800; padding:0; }
QPushButton#send:hover { background:@accent_strong@; }
QPushButton#send:disabled { background:@glass_soft@; color:@subtle@; border:1px solid @border@; }
QToolButton#providerSelector { background:@accent_soft@; color:@text@; border:1px solid @accent_line@; border-radius:@r_md@; padding:5px 10px; font-weight:700; }
QToolButton#providerSelector:hover { background:@accent_soft_strong@; border-color:@accent@; }
QToolButton#providerSelector::menu-indicator { subcontrol-origin:padding; subcontrol-position:bottom right; }
QPushButton#chatFollowButton { background:@glass_raised@; color:@text@; border:1px solid @accent_line@; border-radius:@r_md@; padding:6px 14px; font-weight:700; }
QPushButton#chatFollowButton:hover { background:@accent_soft_strong@; border-color:@accent@; }
QFrame#suggestionCard { background:@glass_strong@; border:1px solid @border@; border-top-color:@edge@; border-radius:@r_lg@; }
QFrame#suggestionCard:hover { border-color:@accent_line@; background:@surface@; }
'''

DASHBOARD = r'''
QWidget#dashboardPage { background:transparent; }
QFrame#dashboardCanvas { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 @panel_top@,stop:0.55 @glass@,stop:1 @panel_bottom@); border:1px solid @hairline@; border-top-color:@edge@; border-bottom:1px solid @edge_accent@; border-radius:@r_xxl@; }
QToolButton#dashboardMenuButton { background:@glass_raised@; color:@muted@; border:1px solid @border@; border-radius:@r_md@; font-size:22px; font-weight:800; min-width:42px; min-height:40px; padding:0 8px; }
QToolButton#dashboardMenuButton:hover { background:@accent_soft_strong@; color:@accent@; border-color:@accent_line@; }
QLabel#dashboardBrand { color:@accent_strong@; font-family:@font_display@; font-size:20px; font-weight:900; letter-spacing:3.4px; }
QLabel#dashboardEyebrow { color:@subtle@; font-size:@fs_micro@; font-weight:850; letter-spacing:2px; }
QLabel#dashboardWelcome { color:@text@; font-family:@font_display@; font-size:35px; font-weight:780; }
QLabel#dashboardSubtitle { color:@muted@; font-size:@fs_body@; }
QLabel#dashboardListenLabel { color:@accent_strong@; font-size:10px; font-weight:850; letter-spacing:1.5px; padding-top:4px; }
QLabel#dashboardOnline { background:@glass_soft@; color:@muted@; border:1px solid @hairline@; border-radius:@r_md@; padding:6px 12px; font-size:@fs_micro@; font-weight:900; letter-spacing:1px; }
QLabel#dashboardOnline[configured="true"] { background:@ok_soft@; color:@ok@; border-color:@ok_line@; }
QLabel#dashboardProvider { background:@accent_soft@; color:@muted@; border:1px solid @accent_line@; border-radius:@r_sm@; padding:6px 10px; font-size:@fs_micro@; font-weight:800; letter-spacing:0.5px; }
QFrame#frostCard { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 @card_top@,stop:1 @card_bottom@); border:1px solid @hairline@; border-top-color:@edge@; border-bottom:1px solid @edge_accent@; border-radius:@r_xl@; }
QFrame#frostCard:hover { border:1px solid @accent_line@; background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 @card_hover_top@,stop:1 @card_hover_bottom@); }
QLabel#cardIcon { color:@accent_strong@; background:qradialgradient(cx:0.35,cy:0.30,radius:0.9,stop:0 @accent_soft_strong@,stop:1 @accent_soft@); border:1px solid @accent_line@; border-radius:@r_md@; font-size:18px; font-weight:800; }
QLabel#cardEyebrow { color:@subtle@; font-size:@fs_micro@; font-weight:850; letter-spacing:1.2px; }
QLabel#cardTitle { color:@text@; font-size:@fs_body@; font-weight:800; }
QLabel#cardDescription { color:@muted@; font-size:@fs_small@; }
QLabel#cardState { background:@glass_soft@; color:@muted@; border:1px solid @hairline@; border-radius:@r_sm@; padding:3px 8px; font-size:@fs_micro@; font-weight:900; letter-spacing:0.8px; }
QLabel#cardState[active="true"] { background:@ok_soft@; color:@ok@; border-color:@ok_line@; }
QPushButton#cardAction { background:@accent_soft@; border:1px solid @accent_line@; border-radius:@r_md@; padding:8px 14px; color:@accent_strong@; font-size:@fs_small@; font-weight:800; }
QPushButton#cardAction:hover { background:@accent_soft_strong@; border-color:@accent@; }
QPushButton#heroOrb { background:transparent; border:0; padding:0; }
QPushButton#heroOrb:focus { outline:0; }
QPushButton#heroListen { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 @accent_strong@,stop:1 @accent@); color:@on_accent@; border:1px solid @accent_strong@; border-radius:@r_lg@; padding:11px 24px; font-weight:850; }
QPushButton#heroListen:hover { background:@accent_strong@; }
QPushButton#heroListen:checked { background:@glass_raised@; color:@accent_strong@; border:1px solid @accent@; }
QCheckBox#dashboardSwitch { spacing:10px; font-size:@fs_small@; font-weight:700; color:@text@; }
QLabel#dashboardFooter { color:@subtle@; font-size:@fs_micro@; letter-spacing:0.5px; }
'''

WORKSPACE = r'''
QFrame#workspaceCanvas { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 @panel_top@,stop:1 @panel_bottom@); border:1px solid @hairline@; border-top-color:@edge@; border-bottom:1px solid @edge_accent@; border-radius:@r_xl@; }
QLabel#workspaceTitle { color:@text@; font-family:@font_display@; font-size:@fs_h1@; font-weight:850; }
QLabel#workspaceSubtitle { color:@muted@; font-size:@fs_small@; }
QFrame#workspaceCard { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 @card_top@,stop:1 @card_bottom@); border:1px solid @hairline@; border-top-color:@edge@; border-bottom:1px solid @edge_accent@; border-radius:@r_lg@; }
QFrame#workspaceCard:hover { border-color:@accent_line@; }
QLabel#workspaceCardTitle { color:@text@; font-size:@fs_body_lg@; font-weight:800; }
QLabel#workspaceCardHint { color:@muted@; font-size:@fs_small@; }
QLabel#sectionTitle { color:@accent@; font-size:@fs_body_lg@; font-weight:800; padding-top:8px; }
QLabel#statusOk { color:@ok@; }
QLabel#statusWarn { color:@warn@; }
QLabel#statusError { color:@danger@; }
QLabel#pageTitleAccent { color:@accent@; font-size:@fs_h2@; font-weight:800; padding:4px 2px; }
QLabel#emptyNote { color:@muted@; padding:26px; }
QLabel#infoText { font-size:@fs_small@; padding:3px; }
QLabel#focusTitle { font-size:@fs_title@; font-weight:700; padding:8px; }
QLabel#focusClock { font-family:@font_display@; font-size:44px; font-weight:800; color:@accent@; padding:12px; }
QWidget#transparentBody { background:transparent; border:0; }
QWidget#transparentBody QLabel { background:transparent; }
'''

SECTIONS = (BASE, INPUTS, BUTTONS, COLLECTIONS, SHELL, CHAT, DASHBOARD, WORKSPACE)


def build_window_qss(palette):
    """Complete application style sheet for ``palette``."""
    values = _vars(palette)
    return _fill('\n'.join(SECTIONS), values)


def build_menu_qss(palette):
    """Stand-alone menu style (kept for widgets that set it explicitly)."""
    values = _vars(palette)
    return _fill(
        "QMenu{background:@surface@;color:@text@;border:1px solid @border_strong@;border-radius:@r_md@;padding:7px;}"
        "QMenu::item{padding:9px 28px 9px 18px;border-radius:@r_xs@;margin:1px 0;}"
        "QMenu::item:selected{background:@selection@;color:@text@;}"
        "QMenu::item:disabled{color:@subtle@;}"
        "QMenu::separator{height:1px;background:@hairline@;margin:6px 10px;}", values)


def build_composer_qss(palette, focused=False):
    """Rounded composer frame; the border and a cyan underglow light up on focus."""
    values = _vars(palette)
    values['composer_border'] = palette['accent'] if focused else palette['border']
    values['composer_edge'] = palette['accent'] if focused else palette['edge_accent']
    return _fill(
        "QFrame#composer{background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 @glass_raised@,stop:1 @glass_strong@);"
        "border:1px solid @composer_border@;border-bottom:1px solid @composer_edge@;border-radius:26px;}", values)
