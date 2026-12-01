"""Tests for lok_ui_kit (pure Python; no Qt needed)."""
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import lok_ui_kit as ui  # noqa: E402

NOW = datetime(2026, 11, 5, 12, 0, 0)


def _session(sid, days_ago, title='x', messages=('hello',), pinned=False):
    when = (NOW - timedelta(days=days_ago)).isoformat()
    return {
        'id': sid, 'title': title, 'updated_at': when, 'pinned': pinned,
        'messages': [{'sender': 'أنت', 'message': m} for m in messages],
    }


# ---- direction ------------------------------------------------------
def test_direction_follows_dominant_script():
    assert ui.text_direction('ازاي اعمل نسخة احتياطية؟') == 'rtl'
    assert ui.text_direction('How do I back this up?') == 'ltr'
    assert ui.text_direction('اشرحلي معنى closure في JavaScript') == 'rtl'
    assert ui.text_direction('12345 !!!') == 'rtl'  # default for the Arabic UI


def test_direction_ignores_code_and_urls():
    text = 'شرح بسيط\n```python\nprint("hello world from python")\n```\nhttps://example.com/very/long'
    assert ui.text_direction(text) == 'rtl'


# ---- markdown -------------------------------------------------------
def test_markdown_basic_blocks():
    out = ui.markdown_to_html('# عنوان\n\nفقرة فيها **غامق** و *مائل* و `code`.\n\n- واحد\n- اتنين\n\n1. أول\n2. تاني')
    assert '<b>غامق</b>' in out and '<i>مائل</i>' in out
    assert out.count('<ul') == 1 and out.count('<li') == 4 and '<ol' in out
    assert 'font-size:21px' in out  # H1


def test_markdown_never_lets_model_html_through():
    out = ui.markdown_to_html('<script>alert(1)</script> <img src=x onerror=1> **ok**')
    assert '<script>' not in out and '<img' not in out
    assert '&lt;script&gt;' in out and '<b>ok</b>' in out


def test_inline_code_is_not_formatted_and_stays_escaped():
    out = ui.inline_markdown('use `a**b**<c>` now')
    assert '**' in out and '<b>' not in out
    assert '&lt;c&gt;' in out


def test_math_asterisks_are_not_italicised():
    assert '<i>' not in ui.inline_markdown('2*3*4 = 24')


def test_local_file_links_are_rendered_as_clickable_safe_links():
    out = ui.inline_markdown('افتح [[LOKY_LINK|ملف PDF|file:///tmp/example.pdf]]')
    assert '<a href="file:///tmp/example.pdf"' in out
    assert 'ملف PDF</a>' in out


def test_code_block_has_header_copy_link_and_roundtrips():
    code = 'x = "100%"\nprint(x)  # %41 stays'
    out = ui.markdown_to_html('قبل\n```python\n' + code + '\n```\nبعد')
    assert 'python' in out and 'نسخ الكود' in out
    m = re.search(r"href='copy://code/([^']+)'", out)
    from urllib.parse import unquote
    assert unquote(m.group(1)) == code
    assert out.index('قبل') < out.index('python') < out.index('بعد')


def test_code_keeps_leading_indentation():
    out = ui.markdown_to_html('```python\n    indented()\n```')
    assert '    indented()' in out


def test_unclosed_fence_from_truncated_reply_is_still_a_code_block():
    out = ui.markdown_to_html('هذا الكود:\n```js\nconsole.log(1)')
    assert 'نسخ الكود' in out and 'console.log(1)' in out and '```' not in out


def test_bullet_list_keeps_direction_per_list():
    ar = ui.markdown_to_html('- نقطة أولى\n- نقطة ثانية')
    en = ui.markdown_to_html('- first point\n- second point')
    assert "dir='rtl'" in ar and "dir='ltr'" in en


# ---- messages -------------------------------------------------------
def test_user_message_is_plain_text_not_markdown():
    out = ui.render_message_html('أنت', '# ليس عنوان *ولا مائل*')
    assert '<b>' not in out and '<i>' not in out and '# ليس عنوان' in out


def test_assistant_message_has_actions_only_when_indexed():
    with_idx = ui.render_message_html('LOKY', 'رد', index=3, can_regen=True)
    assert 'act://copy/3' in with_idx and 'act://speak/3' in with_idx and 'act://regen/3' in with_idx
    no_regen = ui.render_message_html('LOKY', 'رد', index=3, can_regen=False)
    assert 'act://regen' not in no_regen
    assert 'act://' not in ui.render_message_html('LOKY', 'رد')


def test_system_senders_get_a_label_and_no_actions():
    out = ui.render_message_html('خطأ', 'تعذر الاتصال', index=1)
    assert 'خطأ' in out and ui.PALETTE['danger'] in out and 'act://' not in out


def test_legacy_lok_sender_name_is_treated_as_loky():
    assert 'act://copy/0' in ui.render_message_html('LOK', 'hi', index=0)


# ---- sidebar --------------------------------------------------------
def test_date_groups():
    f = lambda d: ui.date_group_label((NOW - timedelta(days=d)).isoformat(), NOW)
    assert (f(0), f(1), f(5), f(20), f(90)) == ('اليوم', 'أمس', 'آخر 7 أيام', 'آخر 30 يومًا', 'أقدم')
    assert ui.date_group_label('garbage', NOW) == 'أقدم'
    assert ui.date_group_label(None, NOW) == 'أقدم'


def test_sidebar_pins_first_then_groups_and_hides_empty_chats():
    sessions = [
        _session('a', 0, 'اليوم'),
        _session('b', 3, 'قديم نسبيًا'),
        _session('c', 40, 'مثبت قديم', pinned=True),
        _session('empty', 0, ui.EMPTY_TITLE, messages=()),
        _session('active-empty', 0, ui.EMPTY_TITLE, messages=()),
    ]
    entries = ui.build_sidebar_entries(sessions, active_id='active-empty', now=NOW)
    labels = [(k, v if k == 'header' else v['id']) for k, v in entries]
    assert labels[0] == ('header', 'المثبتة') and labels[1] == ('chat', 'c')
    ids = [v for k, v in labels if k == 'chat']
    assert 'empty' not in ids and 'active-empty' in ids
    assert ('header', 'اليوم') in labels and ('header', 'آخر 7 أيام') in labels


def test_sidebar_search_matches_title_and_message_text_arabic_normalised():
    sessions = [
        _session('a', 0, 'نسخة احتياطية', messages=('كيف اعمل باك اب',)),
        _session('b', 1, 'شيء آخر', messages=('أريد إنشاء ملف',)),
    ]
    by_title = ui.build_sidebar_entries(sessions, 'احتياطيه', now=NOW)  # ة/ه normalised
    assert [v['id'] for k, v in by_title if k == 'chat'] == ['a']
    by_body = ui.build_sidebar_entries(sessions, 'انشاء', now=NOW)  # أ إ/ا normalised
    assert [v['id'] for k, v in by_body if k == 'chat'] == ['b']
    assert [k for k, v in ui.build_sidebar_entries(sessions, 'لا شيء هنا', now=NOW)] == []


# ---- misc -----------------------------------------------------------
def test_greeting_by_hour():
    assert ui.greeting(datetime(2026, 1, 1, 8)) == 'صباح الخير'
    assert ui.greeting(datetime(2026, 1, 1, 14)) == 'نهارك سعيد'
    assert ui.greeting(datetime(2026, 1, 1, 21)) == 'مساء الخير'
    assert ui.greeting(datetime(2026, 1, 1, 2)) == 'مساء الخير'


def test_typing_frames_cycle():
    assert len({ui.typing_text(i) for i in range(3)}) == 3
    assert ui.typing_text(3) == ui.typing_text(0)


def test_stylesheets_have_no_unresolved_tokens_and_balanced_braces():
    for qss in (ui.WINDOW_QSS, ui.MENU_QSS, ui.composer_qss(True), ui.composer_qss(False)):
        assert '@' not in qss
        assert qss.count('{') == qss.count('}')


def test_suggestions_are_well_formed():
    assert len(ui.SUGGESTIONS) == 4
    assert all(label and prompt for label, prompt in ui.SUGGESTIONS)


def test_frost_theme_is_default_and_all_presets_rebuild_stylesheets():
    ui.set_theme('frost')  # LUNA Eclipse is now the default; Frost stays selectable
    assert ui.PALETTE['bg'] == '#071521'
    assert ui.PALETTE['accent'] == '#53DDF5'
    assert ui.PALETTE['text'] == '#E8F8FF'
    for preset in ('luna', 'frost', 'dark', 'blue', 'light'):
        sheet = ui.set_theme(preset)
        assert '@' not in sheet
        assert sheet.count('{') == sheet.count('}')
    ui.set_theme('frost')
    assert ui.PALETTE['accent'] == '#53DDF5'


def test_assistant_message_uses_luna_frost_card():
    out = ui.render_message_html('LOKY', 'رد', index=2)
    assert 'LUNA' in out
    assert f"bgcolor='{ui.PALETTE['surface_alt']}'" in out
    assert ui.PALETTE['border'] in out
