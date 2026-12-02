"""Editorial chat rendering guards (Concept 2, batch 3)."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'modules' / 'core'))

import luna_design as D  # noqa: E402
import lok_ui_kit as UI  # noqa: E402


def _themed():
    UI.set_theme('alabaster')
    palette = dict(UI.PALETTE)
    return palette


def test_loky_signature_is_editorial_serif():
    palette = _themed()
    html_msg = UI.render_message_html('LOKY', 'مرحبا')
    assert 'font-style:italic' in html_msg
    assert 'Newsreader' in html_msg
    assert "color:%s" % palette['accent'] in html_msg
    assert 'letter-spacing:1.5px' not in html_msg


def test_assistant_card_is_elevated_surface():
    palette = _themed()
    html_msg = UI.render_message_html('LOKY', 'نص')
    assert "bgcolor='%s'" % palette['surface'] in html_msg
    assert "bgcolor='%s'" % palette['surface_alt'] + "'" not in html_msg.split('Luna')[1].split('</table>')[0]


def test_user_bubble_is_tinted_paper():
    palette = _themed()
    user = UI.render_message_html('أنت', 'سؤال')
    assert "bgcolor='%s'" % palette['surface_alt'] in user
    assert "bordercolor='%s'" % palette['border'] in user
    assert palette['accent_dim'] not in user.split('data:image')[0].split('</td>')[1]


def test_code_and_actions_use_mono_stack():
    _themed()
    assert 'JetBrains Mono' in UI.code_block_html('python', 'print(1)')
    assert 'JetBrains Mono' in UI.actions_html(0, 'rtl', True)
    code_only = UI.render_text_blocks('نص `كود` مضمّن')
    assert 'JetBrains Mono' in code_only


def test_headings_are_serif_in_markdown():
    _themed()
    rendered = UI.render_text_blocks('# عنوان رئيسي\n\n## فرعي')
    assert rendered.count('Newsreader') >= 2
    assert 'font-weight:750' not in rendered


def test_direction_and_avatars_untouched():
    _themed()
    user = UI.render_message_html('أنت', 'مرحبا')
    loky = UI.render_message_html('LOKY', 'أهلاً')
    assert "data:image/png;base64," in user and "data:image/png;base64," in loky
    assert "width='42'" in user and "width='42'" in loky
    arabic = UI.render_message_html('LOKY', 'نص عربي')
    assert "dir='rtl'" in arabic


def test_theme_switch_keeps_rendering_coherent():
    for theme in D.THEME_NAMES:
        UI.set_theme(theme)
        html_msg = UI.render_message_html('LOKY', 'نص')
        assert UI.PALETTE['surface'] in html_msg
    UI.set_theme('dark')
