"""Design system tests: themes, tokens and stylesheet generation."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'modules' / 'core'))

import luna_design as D  # noqa: E402
import lok_ui_kit as UI  # noqa: E402
from luna_design import qss  # noqa: E402
from luna_design.tokens import COLOR_ROLES, mix_hex, readable_text  # noqa: E402


def test_tokens_are_complete():
    for key in ('dark', 'light', 'veio_night'):
        theme = D.build_theme(key)
        missing = [role for role in COLOR_ROLES if role not in theme]
        assert not missing, f'{key} theme missing roles: {missing}'



def test_violet_glass_is_the_default_brand_theme():
    assert D.DEFAULT_THEME == 'violet_glass'
    assert D.DEFAULT_ACCENT == 'periwinkle'
    assert UI.THEME_DEFAULT_ACCENT == D.THEME_DEFAULT_ACCENT
    assert D.THEME_DEFAULT_ACCENT['violet_glass'] == 'periwinkle'
    assert D.THEME_DEFAULT_ACCENT['veio_night'] == 'periwinkle'
    assert D.THEME_DEFAULT_ACCENT['dark'] == 'jade'  # preserve the old dark-theme default
    assert D.THEME_DEFAULT_ACCENT['light'] == 'jade'
    assert D.THEME_DEFAULT_ACCENT['frost'] == 'ice'
    assert D.build_theme('dark')['accent'] == D.ACCENT_PRESETS['jade']['base']
    assert D.build_theme('frost')['accent'] == D.ACCENT_PRESETS['ice']['base']
    assert D.THEME_LABELS['veio_night'] == 'التصميم السابق — VEIO Night'
    assert D.THEME_LABELS['mono_dark'] == 'Mono Ink — داكن'
    classic = D.build_theme('mono_dark')
    assert classic['bg'] == '#0a0a0a'
    assert classic['surface'] == '#151515'
    classic_qss = D.window_qss('mono_dark')
    assert 'border-radius: 0px;' in classic_qss
    assert 'QWidget#chatPage' not in classic_qss
    assert 'QFrame#dashboardCanvas' not in classic_qss
    theme = D.build_theme('veio_night')
    assert theme['bg'] == '#090f1f'
    assert theme['accent'] == '#a99dff'
    assert D.build_theme('veio_night')['success'] != D.build_theme('veio_night')['warn']
    from luna_design.tokens import contrast_ratio
    for role in ('text', 'text_secondary', 'muted'):
        for surface in ('bg', 'bg_elevated', 'surface', 'surface_alt'):
            assert contrast_ratio(theme[role], theme[surface]) >= 4.5
    night_qss = D.window_qss('veio_night')
    assert 'QFrame#dashboardCanvas' in night_qss
    assert 'QFrame#projectCard' in night_qss
    assert 'QWidget#chatPage' in night_qss
    assert 'QTabWidget#settingsSections::pane' in night_qss
    assert 'QTextBrowser#streamPreview' in night_qss
    for selector in (
        'QFrame#appTile',
        'QFrame#extensionStoreCard',
        'QPushButton#extensionPrimaryAction',
        'QDialog#veioSkillCreatorDialog',
        'QDialog#studyCenterDialog',
        'QTextEdit#studySectionOutput',
        'QPushButton#studyCenterNext',
        'QDialog#personalSystemsCenterDialog',
        'QTextBrowser#personalSystemsOutput',
        'QPushButton#personalSystemsAction',
        'QDialog#archiveCenterDialog',
        'QListWidget#veioArchiveItems',
        'QLabel#archiveUnprotectedLegacyContentNotice',
        'QListWidget#semanticMemoryItems',
        'QDialog#integrationsCenter',
        'QWidget#windowsAutomationSettingsPage',
    ):
        assert selector in night_qss
        assert selector not in classic_qss


def test_veio_night_secondary_centers_share_native_control_styles():
    night = D.window_qss('veio_night')
    classic = D.window_qss('dark')
    exclusive_to_night = (
        'QDialogButtonBox QPushButton',
        'QTextBrowser {',
        'QSlider::groove:horizontal',
        'QSlider::handle:horizontal',
        'QSpinBox, QDoubleSpinBox',
        'QDateEdit, QTimeEdit, QDateTimeEdit',
        'QTableView, QTableWidget, QTreeView, QTreeWidget',
        'QHeaderView::section',
        'QStatusBar',
        'QToolButton:hover',
    )
    for selector in exclusive_to_night:
        assert selector in night, f'missing VEIO Night secondary-control style: {selector}'
        assert selector not in classic, f'VEIO-only style leaked into classic theme: {selector}'
    shared_with_classic = (
        'QProgressBar::chunk',
        'QComboBox::drop-down',
    )
    for selector in shared_with_classic:
        assert selector in night and selector in classic, \
            f'secondary-control style must stay shared: {selector}'
    assert 'QTextBrowser#messageBody' in night
    assert 'QFrame#projectCard:hover' in night


def test_light_theme_is_designed_not_inverted():
    dark, light = D.build_theme('dark'), D.build_theme('light')
    assert dark['bg'] != light['bg']
    assert light['surface'] == '#ffffff'
    assert int(dark['text'][-2:], 16) > int(light['text'][-2:], 16)


def test_accents_change_only_accent_family():
    azure = D.build_theme('dark', 'azure')
    rose = D.build_theme('dark', 'rose')
    assert azure['accent'] != rose['accent']
    assert azure['bg'] == rose['bg']
    assert azure['surface'] == rose['surface']


def test_unknown_theme_and_accent_fall_back_safely():
    theme = D.build_theme('nonsense', 'nonsense')
    expected = D.build_theme(D.DEFAULT_THEME, D.DEFAULT_ACCENT)
    assert theme['accent'] == expected['accent']


def test_window_qss_covers_core_selectors():
    qss_text = D.window_qss('dark')
    for selector in ('QMenu', 'QScrollBar', 'QComboBox', 'QToolTip',
                     '#composer', '#topbar', '#chatView', '#welcomeTitle',
                     '#card', '#sidebar', 'QPushButton#send'):
        assert selector in qss_text, f'missing selector: {selector}'


def test_set_theme_updates_palette_and_qss():
    qss_dark = UI.set_theme('dark', 'azure')
    dark_accent = UI.PALETTE['accent']
    qss_light = UI.set_theme('light', 'teal')
    assert UI.PALETTE['accent'] != dark_accent
    assert qss_dark != qss_light
    assert '#ffffff' in qss_light
    UI.set_theme('dark')


def test_composer_qss_reflects_focus():
    focused = UI.composer_qss(True)
    idle = UI.composer_qss(False)
    assert focused != idle
    assert UI.PALETTE['accent'] in focused


def test_system_theme_name_falls_back_without_qt():
    assert UI.system_theme_name(None) == 'violet_glass'



def test_motion_helpers_respect_reduced_motion(monkeypatch):
    from luna_design.motion import attach_depth, fade_in, slide_fade_in
    monkeypatch.setenv('VEIO_REDUCE_MOTION', '1')
    widget = object()
    assert attach_depth(widget) is False
    assert fade_in(widget) is None
    assert slide_fade_in(widget) is None

def test_mix_hex_and_readable_text():
    assert mix_hex('#000000', '#ffffff', 0.5) == '#808080'
    assert mix_hex('#000000', '#ffffff', 0.0) == '#000000'
    assert readable_text('#f5f7fa', '#16212d', '#e9eff7') == '#16212d'
    assert readable_text('#0c121d', '#16212d', '#e9eff7') == '#e9eff7'


def test_qss_module_functions_match_design_module():
    assert qss.window_qss('dark') == D.window_qss('dark')
    assert qss.menu_qss('light') == D.menu_qss('light')


def test_qss_is_structurally_valid():
    """Declaration sanity check inside every rule block of each stylesheet."""
    for theme in D.THEME_NAMES:
        for accent in D.ACCENT_PRESETS:
            for sheet in (D.window_qss(theme, accent), D.menu_qss(theme, accent),
                          D.composer_qss(True, theme, accent), D.composer_qss(False, theme, accent)):
                assert sheet.count('{') == sheet.count('}'), 'unbalanced braces'
                for block in sheet.split('{')[1:]:
                    body = block.split('}')[0].strip()
                    if not body:
                        continue
                    for decl in body.split(';'):
                        decl = decl.strip()
                        if not decl:
                            continue
                        assert ':' in decl, f'declaration missing property: {decl!r}'
                        prop, value = decl.split(':', 1)
                        assert prop.strip(), f'empty property in: {decl!r}'
                        assert value.strip(), f'empty value in: {decl!r}'


def test_wcag_contrast_math():
    from luna_design.tokens import contrast_ratio, relative_luminance
    assert abs(contrast_ratio('#000000', '#ffffff') - 21.0) < 0.01
    assert relative_luminance('#000000') == 0.0
    assert relative_luminance('#ffffff') == 1.0
    assert contrast_ratio('#0c121d', '#0c121d') == 1.0


def test_body_text_meets_wcag_aa():
    """Primary and secondary text keep >= 4.5:1 contrast in every theme."""
    from luna_design.tokens import contrast_ratio
    for theme in ('dark', 'light', 'veio_night'):
        for accent in D.ACCENT_PRESETS:
            t = D.build_theme(theme, accent)
            for fg, bg in (('text', 'bg'), ('text', 'surface'), ('text', 'surface_alt'),
                           ('text_secondary', 'bg'), ('text_secondary', 'surface')):
                assert contrast_ratio(t[fg], t[bg]) >= 4.5, (
                    f'{theme}/{accent}: {fg} on {bg} = {contrast_ratio(t[fg], t[bg]):.2f}')


def test_on_accent_meets_wcag_aa():
    """Button labels on accent fills keep >= 4.5:1 in every theme x accent."""
    from luna_design.tokens import contrast_ratio
    for theme in ('dark', 'light', 'veio_night'):
        for accent in D.ACCENT_PRESETS:
            t = D.build_theme(theme, accent)
            ratio = contrast_ratio(t['on_accent'], t['accent'])
            assert ratio >= 4.5, f'{theme}/{accent}: on_accent = {ratio:.2f}'


def test_motion_stays_snappy():
    """UI motion tokens follow the <300ms interaction rule."""
    for key, value in D.tokens.MOTION.items():
        assert value <= 300, f'motion {key}={value}ms exceeds 300ms'
    assert D.tokens.EASINGS['enter'] == 'OutCubic'
    assert UI.MOTION == dict(D.tokens.MOTION)
    assert UI.EASINGS == dict(D.tokens.EASINGS)
