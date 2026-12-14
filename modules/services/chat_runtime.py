# -*- coding: utf-8 -*-
"""سجل المحادثات وحالة سياق النموذج — منتقاة حرفيًا من main.py (المرحلة 4، دفعة D2: State Owner).

هذه الوحدة هي **المالكة الوحيدة** لحالة المحادثة بعد هذه الدفعتين:
CHAT_DATA وCHAT_EVENT_STORE وconversation (D2a) وattached_files (D2b).

عقد الربط بنمط الدفعات السابقة: `bind(**services)` يقبل أسماء REQUIRED لا غير
(فتبقى أجسام الدوال المنقولة حرفية بلا أي تعديل) ويرفض الناقص والزائد.
`initialize()` تُستدعى من main في نفس موضع كتلة الإقلاع القديمة مباشرة بعد
الربط — فهي تُنشئ conversation وCHAT_EVENT_STORE وCHAT_DATA بنفس الترتيب
والسلوك الحرفي الذي كان في main (جلسة جديدة كل تشغيل مع الاحتفاظ بالسجل).

القراءات من main تتم عبر المفاتيح الصريحة: chat_data() وconversation_ref()
وattachments_ref() (تُعيد الكائن الحي نفسه؛ الإحالات تُلحق/تُعدَّل في مكانه
ولا يُعاد إسناد CHAT_DATA أبدًا بعد initialize، وconversation يُعاد إسناده
داخل هذه الوحدة فقط في rebuild_conversation، وattached_files في
reset_attachments() فقط — دفعة D2b).

ما لم يُنقل (يبقى في main): دوال الواجهة المرتبطة بعناصر Qt (add_chat_message
وattach_paths وfinish_attached_files وrefresh_chat_list وrender_active_session
وأخواتها — تقرأ المرفقات عبر attachments_ref() وتصفّر عبر reset_attachments())
وsend_message (دفعة D4).
"""
from __future__ import annotations

import atexit
import re
import uuid
from datetime import datetime

REQUIRED = (
    'BASE_DIR',
    'CHAT_HISTORY_PATH',
    'SessionEventStore',
    'build_system_prompt',
    'load_json',
    'save_json',
    'UI',
    'PARTIAL_FEATURES',
)
_bound: dict = {}

# حالة المحادثة — ملكية هذه الوحدة من دفعة D2 (لا يملكها main بعد الآن).
CHAT_DATA: dict = {}
CHAT_EVENT_STORE = None
conversation: list = []
attached_files: list = []


def bind(**services) -> None:
    """يربط خدمات الوحدة بالأسماء الأصلية — يرفض الناقص والزائد (fail-closed)."""
    missing = [name for name in REQUIRED if name not in services]
    extra = [name for name in services if name not in REQUIRED]
    if missing or extra:
        raise TypeError(f'chat_runtime bind: missing={missing} extra={extra}')
    for name, value in services.items():
        globals()[name] = value
    _bound.update(services)


def bound() -> dict:
    """أسماء الخدمات المربوطة فعليًا (للحراسة والاختبارات)."""
    return dict(_bound)


def initialize() -> None:
    """التهيئة المبكرة — نفس كتلة main الحرفية بعد الربط مباشرة."""
    global CHAT_EVENT_STORE, CHAT_DATA, conversation
    conversation = [{'role': 'system', 'content': build_system_prompt()}]

    # JSON remains the compatibility snapshot and recovery source. The SQLite
    # journal is a secondary append-only event history, written only after the
    # atomic JSON snapshot succeeds.
    CHAT_EVENT_STORE = None
    try:
        CHAT_EVENT_STORE = SessionEventStore(BASE_DIR / 'lok_data' / 'chat_sessions.sqlite3')
        atexit.register(CHAT_EVENT_STORE.close)
    except Exception:
        CHAT_EVENT_STORE = None

    _loaded_chat_data = load_json(CHAT_HISTORY_PATH, None)
    if isinstance(_loaded_chat_data, dict) and isinstance(_loaded_chat_data.get('sessions'), list):
        CHAT_DATA = _loaded_chat_data
    else:
        try:
            CHAT_DATA = CHAT_EVENT_STORE.snapshot() if CHAT_EVENT_STORE is not None else {}
        except Exception:
            CHAT_DATA = {}

    if not isinstance(CHAT_DATA, dict):
        CHAT_DATA = {}
    if not isinstance(CHAT_DATA.get('sessions'), list):
        CHAT_DATA['sessions'] = []
    if not CHAT_DATA['sessions']:
        # أول تشغيل: أنشئ جلسة واحدة فقط.
        _startup_session = new_session_data()
        CHAT_DATA['sessions'] = [_startup_session]
        CHAT_DATA['active_id'] = _startup_session['id']
    else:
        if not CHAT_DATA.get('active_id'):
            CHAT_DATA['active_id'] = CHAT_DATA['sessions'][0]['id']
        # كل تشغيل لاحق يبدأ محادثة جديدة مع الاحتفاظ بالسجل السابق.
        _startup_session = new_session_data()
        CHAT_DATA['sessions'].append(_startup_session)
        CHAT_DATA['active_id'] = _startup_session['id']


def chat_data() -> dict:
    """قاموس المحادثات الحي (قراءة آمنة من main بعد نقل الملكية)."""
    return CHAT_DATA


def conversation_ref() -> list:
    """قائمة سياق النموذج الحية (قراءة آمنة من main بعد نقل الملكية)."""
    return conversation


def attachments_ref() -> list:
    """قائمة المرفقات الحية (قراءة آمنة من main بعد نقل الملكية — دفعة D2b)."""
    return attached_files


def reset_attachments() -> None:
    """تصفير المرفقات — الإسناد الوحيد لـattached_files خارج initialize يتم هنا."""
    global attached_files
    attached_files = []


def new_session_data():
    return {'id': uuid.uuid4().hex, 'title': 'محادثة جديدة',
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat(), 'messages': []}


def active_session():
    for s in CHAT_DATA['sessions']:
        if s.get('id') == CHAT_DATA.get('active_id'):
            return s
    s = CHAT_DATA['sessions'][0] if CHAT_DATA['sessions'] else new_session_data()
    if not CHAT_DATA['sessions']:
        CHAT_DATA['sessions'].append(s)
    CHAT_DATA['active_id'] = s['id']
    return s


def persist_chats():
    global CHAT_EVENT_STORE
    # Persist the legacy snapshot first; a journal failure must never cause
    # next startup to prefer a stale SQLite projection over newer chat JSON.
    save_json(CHAT_HISTORY_PATH, CHAT_DATA)
    if CHAT_EVENT_STORE is not None:
        try:
            CHAT_EVENT_STORE.sync(CHAT_DATA)
        except Exception:
            # Keep the application usable; the JSON snapshot remains current.
            try:
                CHAT_EVENT_STORE.close()
            except Exception:
                pass
            CHAT_EVENT_STORE = None


def record_chat_event(event_type, session_id=None, **payload):
    """سجّل حدثًا حيًا في دفتر الأحداث (turns/أدوات/fork) — عزل كامل: فشل الدفتر
    لا يمس مسار المحادثة أبدًا، بنفس عقد persist_chats."""
    store = CHAT_EVENT_STORE
    if store is None:
        return False
    try:
        store.record(event_type, session_id=session_id, payload=payload)
        return True
    except Exception:
        return False


def chat_journal_report():
    """تقرير سلامة دفتر الأحداث للفحص والتشخيص — بلا استثناءات."""
    store = CHAT_EVENT_STORE
    if store is None:
        return None
    try:
        return store.integrity_report()
    except Exception:
        return None


def fork_active_session():
    """افرع الجلسة النشطة: نسخة كاملة من رسائلها تصبح الجلسة النشطة.

    الفرق يُزامَن في الإسقاط أولًا (persist_chats) ثم يُسجَّل حدث
    session_forked في الدفتر — فشل الدفتر لا يمنع الفرض أبدًا.
    """
    import copy
    source = active_session()
    fork = copy.deepcopy(source)
    fork['id'] = uuid.uuid4().hex
    fork['title'] = f"{str(source.get('title') or 'محادثة جديدة').strip()[:140]} (فرع)"
    fork['created_at'] = datetime.now().isoformat()
    fork['updated_at'] = fork['created_at']
    CHAT_DATA['sessions'].append(fork)
    CHAT_DATA['active_id'] = fork['id']
    persist_chats()
    record_chat_event('session_forked', fork['id'],
                      fork_id=fork['id'],
                      up_to_message_index=max(0, len(fork.get('messages', [])) - 1),
                      title=fork['title'])
    # فهرس المحادثات: العلاقة forked_from تُسجَّل تلقائيًا — فشل الفهرس لا يمس الفرض أبدًا.
    try:
        from veio_conversation_graph import CONVERSATION_GRAPH
        CONVERSATION_GRAPH.register_conversation(
            str(source.get('id', '')), title=str(source.get('title', ''))[:200],
            updated_at=str(source.get('updated_at', ''))[:80])
        CONVERSATION_GRAPH.register_conversation(
            fork['id'], title=str(fork.get('title', ''))[:200],
            updated_at=str(fork.get('updated_at', ''))[:80])
        CONVERSATION_GRAPH.link(fork['id'], str(source.get('id', '')),
                                'forked_from', evidence='فرع تلقائي من داخل VEIO',
                                created_by='system')
    except Exception:
        pass
    return fork


def refresh_system_prompt():
    if conversation:
        conversation[0]['content'] = build_system_prompt()


def make_conversation_title(message):
    """استخرج عنوانًا موضوعيًا قصيرًا من معنى الرسالة بدل الاكتفاء بأول كلمة."""
    text = re.sub(r'```.*?```', ' ', str(message), flags=re.S)
    text = re.sub(r'https?://\S+', ' ', text)
    text = re.sub(r'[^\w\u0621-\u064A\u0660-\u0669]+', ' ', text).strip()
    words = text.split()
    if not words:
        return 'محادثة جديدة'
    starters = {
        'عايز','عاوزه','عاوز','محتاج','محتاجه','ممكن','لو','سمحت','من','فضلك','لي',
        'هل','ايه','إيه','ما','ماذا','كيف','ازاي','إزاي','اشرح','شرح','اعمل','اعمللي',
        'تقولي','تقوليلي','تقول','قولي','اعرف','أعرف','عايزاعرف','اعملي','ساعدني','ساعد',
        'يا','لوك','لوكي','عندي','عندك','هو','هي','ده','دي','دا','هذا','هذه',
        'انا','أنا','اريد','أريد','يرجى','برجاء'
    }
    meaningful = [w for w in words if w.lower() not in starters and len(w) > 1]
    if not meaningful:
        meaningful = words
    # نحتفظ بعبارة موضوعية قصيرة من الكلمات الدالة، مع تجنب العناوين الطويلة.
    title = ' '.join(meaningful[:5]).strip()
    return title[:42].rstrip() or 'محادثة جديدة'


def _mirror_to_conversation(sender, message):
    """كل كلام المحادثة (حتى الأوامر اللي اتنفذت محليًا) يدخل سياق النموذج، عشان يفتكر كل حاجة من غير شرح تاني."""
    try:
        if PARTIAL_FEATURES.state.get('privacy_mode') == 'private':
            return  # وضع الخصوصية: ما نخلطش كلام الوضع الخاص بسياق هيتبعت للسحابة لاحقًا
        text = str(message or '').strip()
        if not text:
            return
        if sender in UI.USER_SENDERS:
            conversation.append({'role': 'user', 'content': text[:6000], 'mirror': True})
        elif sender == 'LOKY':
            last = conversation[-1] if conversation else {}
            if last.get('role') == 'assistant' and last.get('content') == message:
                return  # الرد اتسجل بالفعل (ردود النموذج)
            conversation.append({'role': 'assistant', 'content': text[:3000]})
    except Exception:
        pass


def _replace_mirrored_user_turn(full_content):
    """استبدل نسخة رسالة المستخدم المرئية بنسختها الكاملة (فيها محتوى الملفات) قبل الإرسال للنموذج."""
    if conversation and conversation[-1].get('role') == 'user' and conversation[-1].get('mirror'):
        conversation.pop()
    conversation.append({'role': 'user', 'content': full_content})


_SOURCES_MARKER = '🌐 مصادر من الإنترنت:'
_SOURCES_URL_RE = re.compile(r'''https?://[^\s<>"']+''')


def extract_message_sources(text):
    """روابط حقيقية فقط — ما سجّله LUNA تحت عنوان مصادر الإنترنت في ردّه."""
    block = str(text).partition(_SOURCES_MARKER)[2]
    urls, seen = [], set()
    for match in _SOURCES_URL_RE.findall(block):
        url = match.rstrip('.,;:،')
        if url not in seen:
            seen.add(url); urls.append(url)
    return urls[:6]


def collect_session_sources():
    urls, seen = [], set()
    for item in active_session().get('messages', []):
        if item.get('sender') in UI.USER_SENDERS:
            continue
        for url in extract_message_sources(item.get('message', '')):
            if url not in seen:
                seen.add(url); urls.append(url)
    return urls[:8]


def rebuild_conversation():
    global conversation
    conversation = [{'role': 'system', 'content': build_system_prompt()}]
    for item in active_session().get('messages', []):
        sender = item.get('sender')
        if sender in ('أنت', 'أنت (صوت)'):
            conversation.append({'role': 'user', 'content': item.get('message', '')})
        elif sender == 'LOKY':
            conversation.append({'role': 'assistant', 'content': item.get('message', '')})
