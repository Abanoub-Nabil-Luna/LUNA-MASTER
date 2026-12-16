"""LUNA UI kit: pure-Python helpers for the desktop chat front end.

Nothing in this module imports Qt, so everything here can be unit-tested
without a display. main.py owns the widgets; this file owns message HTML,
simple Markdown, greeting text and the date-grouped sidebar model.

Theming delegates to the ``luna_design`` package (tokens, themes, stylesheets);
this module keeps the long-standing public API used by main.py and the tests.
"""
from lok_brand import brandify
import html
import base64
from pathlib import Path
import re
from datetime import datetime
from urllib.parse import quote

import luna_design as _design
from luna_design.tokens import FONT_FAMILY_MONO as _MONO_STACK
from luna_design.tokens import FONT_FAMILY_SERIF as _SERIF_STACK

THEME_PRESETS = dict(_design.THEME_LABELS)
THEME_LABELS = dict(THEME_PRESETS)
ACCENT_LABELS = dict(_design.ACCENT_LABELS)
DEFAULT_THEME = _design.DEFAULT_THEME
DEFAULT_ACCENT = _design.DEFAULT_ACCENT
GLASS_THEME_NAMES = frozenset(_design.GLASS_THEME_NAMES)
LIGHT_THEMES = frozenset(_design.LIGHT_THEMES)
THEME_DEFAULT_ACCENT = dict(_design.THEME_DEFAULT_ACCENT)
MOTION = dict(_design.tokens.MOTION)
EASINGS = dict(_design.tokens.EASINGS)
clamp_font_scale = _design.clamp_font_scale
FONT_SCALE_MIN = _design.FONT_SCALE_MIN
FONT_SCALE_MAX = _design.FONT_SCALE_MAX

PALETTE = _design.palette()
WINDOW_QSS = ''
MENU_QSS = ''
USER_SENDERS = ('أنت', 'أنت (صوت)')
DEFAULT_HINT = 'قد تخطئ LUNA أحياناً. راجع النتائج المهمة.'
EMPTY_TITLE = 'محادثة جديدة'

# (label shown on the chip, text placed in the input box)
SUGGESTIONS = [
    ('📋  إحاطة بمهامي', 'إحاطة'),
    ('🧰  اعرض أوامر الميزات', 'اعرض أوامر الميزات'),
    ('⏰  ذكّرني بموعد', 'ذكّرني أراجع مهامي الساعة 8'),
    ('💻  ساعدني في كود', 'ساعدني أكتب كود بايثون '),
]

# Suggestions shown on the empty chat canvas. Selection is stable for one seed
# and changes only when a new chat is created or the interface language changes.
SUGGESTION_POOL = {
    'ar': [
        ('📋  إحاطة بمهامي', 'اعرض إحاطة بمهامي الحالية.'),
        ('🧰  اعرض أوامر الميزات', 'اعرض أوامر الميزات'),
        ('⏰  ذكّرني بموعد', 'ذكّرني أراجع مهامي الساعة 8'),
        ('💻  ساعدني في كود', 'ساعدني أكتب كود بايثون '),
        ('🌐  ابحث وأجب', 'ابحث وأجب: '),
        ('📄  لخّص ملف', 'اقرأ الملفات المرفقة ولخّصها'),
        ('🎓  اعمل لي اختبارًا', 'اعمل لي امتحان قصير في '),
        ('🖼  ولّد صورة', 'ولدلي صورة '),
        ('✍️  حسّن صياغة نص', 'حسّن صياغة هذا النص: '),
        ('🧭  خطّط ليومي', 'ساعدني أخطط يومي'),
        ('🔍  اشرح لي مفهومًا', 'اشرح لي ببساطة: '),
        ('🛠  راجع كودي', 'راجع هذا الكود واقترح تحسينات:\n'),
    ],
    'en': [
        ('📋  Brief me on my tasks', 'Give me a concise overview of my current tasks.'),
        ('💻  Help me with code', 'Help me write Python code for '),
        ('🌐  Search and answer', 'Search the web and answer: '),
        ('📄  Summarize a file', 'Read the attached files and summarize them'),
        ('🎓  Quiz me', 'Make me a short quiz on '),
        ('🖼  Generate an image', 'Generate an image of '),
        ('✍️  Polish some text', 'Improve the wording of this text: '),
        ('🧭  Plan my day', 'Help me plan my day'),
        ('🔍  Explain a concept', 'Explain simply: '),
        ('🛠  Review my code', 'Review this code and suggest improvements:\n'),
        ('⏰  Remind me', 'Remind me to review my tasks at 8.'),
        ('🧰  Show feature commands', 'Show me the available feature commands.'),
    ],
}


def pick_suggestions(seed, count=4, lang='ar'):
    """Return a deterministic, duplicate-free set of suggestion chips."""
    import random
    pool = SUGGESTION_POOL.get(str(lang)) or SUGGESTION_POOL['ar']
    count = max(1, min(int(count), len(pool)))
    return random.Random(str(seed)).sample(pool, count)


_SENDER_COLORS = {
    'خطأ': 'danger',
    'نظام الأمان': 'warn',
    'الذاكرة': 'warn',
    'الصوت': 'warn',
}


system_theme_name = staticmethod(_design.system_theme_name)


def set_theme(name=DEFAULT_THEME, accent=None, font_scale=None):
    'Switch the desktop theme, accent and text-size scale; returns the full window stylesheet.'
    global PALETTE, WINDOW_QSS, MENU_QSS
    WINDOW_QSS = _design.set_theme(name, accent, font_scale)
    PALETTE = _design.palette()
    MENU_QSS = _design.menu_qss(_design.theme_name(), _design.accent_name(), _design.font_scale())
    return WINDOW_QSS


EXTERNAL_THEMES = {'material-dark', 'material-light', 'darktheme-dark', 'darktheme-light'}


def set_external_theme(app, name):
    'Apply an optional external theme (BSD/MIT) to the running QApplication; Frost stays default.'
    from luna_design.external import apply_external

    return apply_external(app, name)

def composer_qss(focused=False):
    return _design.composer_qss(focused, _design.theme_name(), _design.accent_name(),
                                _design.font_scale())


def command_palette_qss():
    return _design.command_palette_qss(_design.theme_name(), _design.accent_name(),
                                       _design.font_scale(), _design.layout_direction())


def set_layout_direction(direction='rtl'):
    'Switch RTL/LTR app-wide and rebuild both stylesheets; returns the window stylesheet.'
    global WINDOW_QSS, MENU_QSS
    WINDOW_QSS = _design.set_layout_direction(direction)
    MENU_QSS = _design.MENU_QSS
    return WINDOW_QSS


def layout_direction():
    'Current layout direction (delegates to luna_design).'
    return _design.layout_direction()


def theme_name():
    'Name of the currently active theme (delegates to luna_design).'
    return _design.theme_name()


def palette():
    'Colour roles of the active theme (copy — callers must not mutate).'
    return _design.palette()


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
                f"<span style=\"font-family:{_MONO_STACK};"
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
            f"font-family:{_SERIF_STACK};font-weight:600;color:{PALETTE['text']};'>{inline_markdown(raw)}</p>")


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
        f"<span style='color:{PALETTE['muted']};font-family:{_MONO_STACK};font-size:11px;'>{lang}</span>"
        f"&nbsp;&nbsp;&nbsp;<a href='copy://code/{encoded}' "
        f"style='color:{PALETTE['accent']};text-decoration:none;font-family:{_MONO_STACK};font-size:11px;'>⧉ نسخ الكود</a></td></tr>"
        f"<tr><td bgcolor='{PALETTE['code_bg']}'>"
        f"<pre style=\"margin:0;white-space:pre-wrap;color:{PALETTE['text']};font-family:{_MONO_STACK};"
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
        f"<a href='{href}' style='color:{PALETTE['muted']};text-decoration:none;font-family:{_MONO_STACK};font-size:11px;'>{label}</a>"
        for href, label in links
    )
    return f"<p dir='{direction}' align='{_align(direction)}' style='margin:0 0 16px 0;'>{inner}</p>"


_AVATAR_OVERRIDE = {'user': None, 'luna': None, 'loky': None, 'enabled': True}
_AVATAR_CACHE = {}


def set_avatars(user_path=None, luna_path=None, enabled=True, loky_path=None):
    """صور دائرية مخصصة (PNG) للمستخدم وشخصية LUNA؛ يقبل loky_path كتوافق قديم."""
    if luna_path is None:
        luna_path = loky_path
    _AVATAR_OVERRIDE['user'] = user_path or None
    _AVATAR_OVERRIDE['luna'] = luna_path or None
    _AVATAR_OVERRIDE['loky'] = luna_path or None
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
    filename = 'user_avatar.png' if kind == 'user' else 'luna_avatar.png'
    avatar_kind = 'user' if kind == 'user' else 'luna'
    custom = _AVATAR_OVERRIDE.get(avatar_kind) or _AVATAR_OVERRIDE.get('loky')
    path = Path(custom) if custom else Path(__file__).resolve().parent / 'assets' / 'chat_avatars' / filename
    try:
        return (f"<img src='{_avatar_data_uri(path)}' width='{size}' height='{size}' "
                f"style='width:{size}px;height:{size}px;border-radius:{size//2}px;'/>")
    except Exception:
        return "<span style='font-size:22px;'>" + ('👤' if kind == 'user' else '🤖') + '</span>'


def render_message_html(sender, message, index=None, can_regen=False):
    """HTML for one chat message.

    User: shaded block on the right. Assistant (LUNA): a themed glass card across the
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
            f"<table dir='ltr' align='right' cellspacing='0' cellpadding='13' bgcolor='{PALETTE['surface_alt']}' border='1' bordercolor='{PALETTE['border']}'>"
            f"<tr><td bgcolor='{PALETTE['surface_alt']}'>"
            f"<div dir='{direction}' align='{_align(direction)}' style='line-height:160%;font-size:15px;color:{PALETTE['text']};'>"
            f"{content}</div></td></tr></table></td>"
            f"<td width='50' align='right' valign='top' style='padding-left:8px;'>{avatar}</td>"
            "</tr></table>"
        )

    label = ''
    if sender == 'LOKY':
        label = (f"<p dir='ltr' align='left' style='margin:0 0 9px 0;font-size:13px;"
                 f"font-family:{_SERIF_STACK};font-style:italic;color:{PALETTE['text']};"
                 f"'>Luna <span style='color:{PALETTE['accent']};'>✦</span></p>")
    else:
        color = PALETTE[_SENDER_COLORS.get(sender, 'muted')]
        label = (f"<p dir='rtl' align='right' style='margin:0 0 7px 0;font-size:12px;font-weight:700;"
                 f"color:{color};'>{html.escape(brandify(sender))}</p>")
    body = markdown_to_html(text)
    actions = actions_html(index, direction, can_regen) if sender == 'LOKY' and index is not None else ''
    bottom = 2 if actions else 18
    avatar = _chat_avatar_html('luna')
    content_block = (
        f"<table width='100%' cellspacing='0' cellpadding='14' bgcolor='{PALETTE['surface']}' "
        f"border='1' bordercolor='{PALETTE['border']}' style='margin-top:10px;margin-bottom:{bottom}px;'>"
        f"<tr><td bgcolor='{PALETTE['surface']}'>{label}{body}</td></tr></table>{actions}"
    )
    return (
        "<table width='100%' dir='ltr' cellspacing='0' cellpadding='0' style='margin-top:4px;margin-bottom:8px;'><tr>"
        f"<td width='50' align='left' valign='top' style='padding-right:8px;'>{avatar}</td>"
        f"<td align='left' valign='top'>{content_block}</td>"
        "</tr></table>"
    )
