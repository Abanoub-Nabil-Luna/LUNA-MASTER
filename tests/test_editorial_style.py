"""Editorial styling guards (Concept 2, batch 2): typography, radii, composer edge."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'modules' / 'core'))

import luna_design as D  # noqa: E402
from luna_design.tokens import RADIUS  # noqa: E402


def _rule(qss_text: str, selector: str) -> str:
    for names, body in re.findall(r'([^{}]+)\{([^}]*)\}', qss_text):
        if selector in names:
            return body
    raise AssertionError(f'selector not found: {selector}')


def test_serif_headings_use_editorial_stack():
    for theme in ('dark', 'light', 'alabaster'):
        qss_text = D.window_qss(theme)
        for selector in ('QLabel#brand', 'QLabel#pageTitle', 'QLabel#welcomeTitle',
                         'QLabel#sectionTitle', 'QLabel#cardTitle'):
            rule = _rule(qss_text, selector)
            assert 'Newsreader' in rule, f'{theme}/{selector} is not serif'
            assert "font-weight: 600" in rule, f'{theme}/{selector} weight is not editorial 600'


def test_meta_labels_use_mono_stack():
    qss_text = D.window_qss('alabaster')
    for selector in ('QLabel#modelChip', 'QLabel#eyebrow', 'QLabel#dashboardEyebrow',
                     'QLabel#focusClock'):
        assert 'JetBrains Mono' in _rule(qss_text, selector), selector


def test_body_stays_sans_serif():
    qss_text = D.window_qss('alabaster')
    base = _rule(qss_text, 'QWidget, QDialog, QMainWindow')
    assert 'Plus Jakarta Sans' in base
    assert 'IBM Plex Sans Arabic' in base
    composer_input = _rule(qss_text, 'QPlainTextEdit#composerInput')
    assert 'Newsreader' not in composer_input


def test_editorial_radius_scale():
    assert RADIUS['sm'] >= 8
    assert RADIUS['md'] >= 12
    assert RADIUS['lg'] >= 16
    assert RADIUS['xl'] >= 18
    qss_text = D.window_qss('alabaster')
    assert f"border-radius: {RADIUS['xl']}px" in _rule(qss_text, 'QFrame#composer')


def test_composer_rests_on_strong_edge():
    t = D.build_theme('alabaster')
    idle = D.composer_qss(False, 'alabaster')
    focused = D.composer_qss(True, 'alabaster')
    assert t['border_strong'] in idle
    assert t['accent'] in focused
    assert idle != focused


def test_eyebrow_uses_accent_voice():
    qss_text = D.window_qss('alabaster')
    rule = _rule(qss_text, 'QLabel#eyebrow')
    assert D.build_theme('alabaster')['accent'] in rule
    assert 'letter-spacing: 1px' in rule


def test_all_themes_stay_structurally_valid():
    for theme in D.THEME_NAMES:
        for sheet in (D.window_qss(theme), D.menu_qss(theme)):
            assert sheet.count('{') == sheet.count('}')
