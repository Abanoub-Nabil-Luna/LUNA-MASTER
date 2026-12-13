# -*- coding: utf-8 -*-
"""معالجات الأوامر النصية — منتقاة حرفيًا من main.py (المرحلة 3، دفعة 4).

الأوامر النصية للمستخدم التي تُوجَّه من send_message قبل استدعاء النموذج:
- normalize_arabic_numbers: توحيد الأرقام العربية في مدخلات المستخدم.
- handle_reminder_command: تذكيرات ومؤقتات ومتكررات (RRULE/cron/نصية).
- handle_daily_memory_command: تحكم صريح في الذاكرة اليومية والذاكرة المستمرة.
- handle_provider_status_command: حالة مزودي النماذج والمفاتيح.
- handle_error_log_command: عرض سجل الأخطاء.
- handle_memory_command: حفظ/حذف/عرض ذاكرة LUNA.
- _parse_study_answers: تحليل إجابات التصحيح (دفعة D3 جزء ب).

عقد ربط صارم بنمط العمال والعناصر والجسور: `bind(**services)` يقبل 14 اسمًا
بالأسماء الأصلية نفسها (فتبقى أجسام الدوال حرفية) ويرفض الناقص والزائد.
كل الأسماء المربوطة تُقرأ وقت تنفيذ الدوال (أول أمر من المستخدم) لا وقت
التثبيت — لذا الربط المتأخر قبل `app.exec()` آمن ومكافئ لنطاق main السابق.

ملاحظة نطاق موثقة: `handle_utility_timer_command` و`handle_extended_feature_command`
بقيتا في main.py عمدًا لأنهما تستخدمان `global` (UTILITY_TIMER_STARTED_AT /
UTILITY_TIMER_DURATION_MS / VOICE_RATE) — نقلها كان سيقسّم الحالة القابلة
للتغيير بين main والوحدة الجديدة، وهذا تغيير سلوكي ممنوع بقواعد الخطة.
"""
from __future__ import annotations

import os
import re
from datetime import datetime, timedelta

from loky_media_study_tools import parse_mcq_answers

REQUIRED = ('BASE_DIR', 'DAILY_MEMORY', 'DailyMemoryError', 'LOK',
            'MEDIA_STUDY', 'MODEL_ROUTER', 'PARTIAL_FEATURES',
            'active_session', 'delete_memory', 'get_memory_text',
            'proactive', 'read_error_log', 'refresh_system_prompt',
            'save_memory')
_bound: dict = {}

# أسماء الموديل المربوطة (تُقرأ داخل أجسام الدوال وقت التنفيذ فقط)
BASE_DIR = None
DAILY_MEMORY = None
DailyMemoryError = None
LOK = None
MEDIA_STUDY = None
MODEL_ROUTER = None
PARTIAL_FEATURES = None
active_session = None
delete_memory = None
get_memory_text = None
proactive = None
read_error_log = None
refresh_system_prompt = None
save_memory = None


def bind(**services) -> None:
    """يربط خدمات الأوامر بالأسماء الأصلية — يرفض الناقص والزائد (fail-closed)."""
    missing = [name for name in REQUIRED if name not in services]
    extra = [name for name in services if name not in REQUIRED]
    if missing or extra:
        raise TypeError(f'services commands bind: missing={missing} extra={extra}')
    for name, value in services.items():
        globals()[name] = value
    _bound.update(services)


def bound() -> dict:
    """نسخة للقراءة من ما رُبط فعليًا — للفحص والاختبارات."""
    return dict(_bound)


def normalize_arabic_numbers(text):
    return text.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789'))


def handle_reminder_command(message):
    text = normalize_arabic_numbers(message.strip()); low = text.lower()
    repeating_patterns = [
        r'^(?:فكرني|ذكرني|اعمل\s+تذكير|اضف\s+تذكير)\s+(.+?)\s+((?:RRULE:|FREQ=).+)$',
        r'^(?:فكرني|ذكرني|اعمل\s+تذكير|اضف\s+تذكير)\s+(.+?)\s+((?:cron:|cron\s+).+)$',
        r'^(?:فكرني|ذكرني|اعمل\s+تذكير|اضف\s+تذكير)\s+(.+?)\s+((?:كل\s+يوم|يوميا|يوميًا)\s+(?:الساعة|الساعه)\s*\d{1,2}(?::\d{2})?(?:\s*(?:صباحا|مساء|am|pm))?)$',
        r'^(?:فكرني|ذكرني|اعمل\s+تذكير|اضف\s+تذكير)\s+(.+?)\s+((?:كل\s+اسبوع|اسبوعيا|أسبوعيًا)\s+(?:يوم\s+)?(?:السبت|الاحد|الأحد|الاثنين|الثلاثاء|الأربعاء|الاربعاء|الخميس|الجمعة)\s+(?:الساعة|الساعه)\s*\d{1,2}(?::\d{2})?(?:\s*(?:صباحا|مساء|am|pm))?)$',
        r'^(?:فكرني|ذكرني|اعمل\s+تذكير|اضف\s+تذكير)\s+(.+?)\s+((?:كل\s+يوم\s+عمل|ايام\s+العمل|أيام\s+العمل)\s+(?:الساعة|الساعه)\s*\d{1,2}(?::\d{2})?(?:\s*(?:صباحا|مساء|am|pm))?)$',
        r'^(?:فكرني|ذكرني|اعمل\s+تذكير|اضف\s+تذكير)\s+(.+?)\s+(كل\s+\d+\s*(?:ثانيه|ثواني|ثانية|دقيقه|دقائق|دقيقة|ساعه|ساعات|ساعة))$',
    ]
    for pattern in repeating_patterns:
        repeated = re.match(pattern, text, re.I)
        if repeated:
            content, schedule = repeated.group(1).strip(), repeated.group(2).strip()
            if not content:
                return 'اكتب محتوى التذكير.'
            try:
                proactive.add_recurring_reminder(
                    content, schedule,
                    target_session_id=str(active_session().get("id", "") or ""),
                )
            except (TypeError, ValueError) as exc:
                return 'تعذر حفظ التذكير المتكرر: ' + str(exc)
            return f"تمام، حفظت تذكيرًا متكررًا: {content} — {schedule}."
    timer_match = re.match(r'^(?:مؤقت|اعمل مؤقت|ابدأ مؤقت)\s+(?:لمدة\s+)?(\d+)\s*(ثانية|ثواني|دقيقة|دقايق|دقائق|ساعة|ساعات)$', text)
    if timer_match:
        amount = int(timer_match.group(1)); unit = timer_match.group(2)
        seconds = amount if unit in ('ثانية', 'ثواني') else amount * (3600 if unit in ('ساعة', 'ساعات') else 60)
        if amount <= 0 or seconds > 7 * 24 * 3600: return 'حدد مدة من ثانية واحدة وحتى 7 أيام.'
        due = datetime.now() + timedelta(seconds=seconds)
        proactive.add_reminder(
            'انتهى المؤقت.', due.isoformat(timespec='seconds'),
            target_session_id=str(active_session().get("id", "") or ""),
        )
        return f'بدأت مؤقت لمدة {amount} {unit}.'
    if low in ('اعرض التذكيرات','عرض التذكيرات','ايه التذكيرات','ما هي التذكيرات','ما التذكيرات','تذكيراتي'):
        items = proactive.list_reminders()
        if not items: return 'مفيش تذكيرات قادمة.'
        return '\n'.join(
            f"{index}. {item['message']} — {item['date_time']}"
            + (f" — متكرر: {item.get('schedule_text', 'نعم')}" if item.get('repeat') else "")
            + (" — متوقف مؤقتًا" if item.get('status') == 'paused' else "")
            for index, item in enumerate(items, 1)
        )
    run_now = re.match(
        r'^(?:نفذ|نفّذ|شغل|شغّل)\s+التذكير\s+(?:رقم\s*)?(\d+)(?:\s+(?:الآن|الان|دلوقتي))?$',
        text,
    )
    if run_now:
        items = proactive.list_reminders()
        index = int(run_now.group(1)) - 1
        if index < 0 or index >= len(items): return 'رقم التذكير غير موجود.'
        return (
            'نفّذت التذكير الآن.'
            if proactive.run_reminder_now(items[index]['id'])
            else 'التذكير متوقف مؤقتًا أو غير موجود.'
        )
    pause = re.match(r'^(?:وقف|أوقف|اوقف|جمّد|جمد)\s+التذكير\s+(?:رقم\s*)?(\d+)$', text)
    if pause:
        items = proactive.list_reminders()
        index = int(pause.group(1)) - 1
        if index < 0 or index >= len(items): return 'رقم التذكير غير موجود.'
        return 'تم إيقاف التذكير مؤقتًا.' if proactive.pause_reminder(items[index]['id']) else 'التذكير متوقف بالفعل أو غير موجود.'
    resume = re.match(r'^(?:استأنف|استكمل|كمل)\s+التذكير\s+(?:رقم\s*)?(\d+)$', text)
    if resume:
        items = proactive.list_reminders()
        index = int(resume.group(1)) - 1
        if index < 0 or index >= len(items): return 'رقم التذكير غير موجود.'
        return 'تم استئناف التذكير.' if proactive.resume_reminder(items[index]['id']) else 'التذكير غير متوقف أو غير موجود.'
    cancel = re.search(r'(?:الغ|إلغاء|احذف|امسح)\s+التذكير\s+(?:رقم\s*)?(\d+)', text)
    if cancel:
        items = proactive.list_reminders()
        index = int(cancel.group(1)) - 1
        if index < 0 or index >= len(items): return 'رقم التذكير غير موجود.'
        return 'تم إلغاء التذكير.' if proactive.cancel_reminder(items[index]['id']) else 'تعذر إلغاء التذكير.'
    match = re.search(r'(?:فكرني|ذكرني|اعمل\s+تذكير|اضف\s+تذكير)\s+(?:إن|أن)?\s*(.*?)\s+(?:الساعة|الساعه|على\s+الساعة|على\s+الساعه)\s*(\d{1,2})(?::(\d{2}))?', text, re.I)
    if not match: return None
    content = match.group(1).strip(); hour = int(match.group(2)); minute = int(match.group(3) or 0)
    if not content: return 'اكتب محتوى التذكير.'
    if not (0 <= hour <= 23 and 0 <= minute <= 59): return 'الوقت غير صحيح.'
    tomorrow = any(w in content for w in ('بكرة','بكره','غدا','غداً'))
    for w in ('بكرة','بكره','غدا','غداً'): content = content.replace(w, '')
    now = datetime.now(); due = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if tomorrow: due += timedelta(days=1)
    elif due <= now: return 'الوقت ده عدى النهارده. اكتب بكرة لو عايز التذكير في اليوم التالي.'
    proactive.add_reminder(
        content.strip(), due.isoformat(timespec='seconds'),
        target_session_id=str(active_session().get("id", "") or ""),
    )
    return f"تمام، هفكّرك بـ {content.strip()} الساعة {hour:02d}:{minute:02d}."


def handle_daily_memory_command(message):
    """Explicit controls for daily adaptation; never stores raw chat messages."""
    text = str(message or '').strip()
    try:
        match = re.match(r'^(?:احفظ|سجل) تفضيل(?:ك|ي)?(?: الدائم)?\s*[:：]?\s*(.+)$', text, re.I)
        if match:
            result = DAILY_MEMORY.add_preference(match.group(1), source='explicit_user')
            refresh_system_prompt()
            return result

        match = re.match(r'^(?:سجل|احفظ) هدف اليوم\s*[:：]?\s*(.+)$', text, re.I)
        if match:
            result = DAILY_MEMORY.set_daily_item('goals', match.group(1))
            refresh_system_prompt()
            return result

        match = re.match(r'^(?:سجل|احفظ) إنجاز اليوم\s*[:：]?\s*(.+)$', text, re.I)
        if match:
            result = DAILY_MEMORY.set_daily_item('achievements', match.group(1))
            refresh_system_prompt()
            return result

        match = re.match(r'^(?:سجل|احفظ) ملاحظة اليوم\s*[:：]?\s*(.+)$', text, re.I)
        if match:
            result = DAILY_MEMORY.set_daily_item('notes', match.group(1))
            refresh_system_prompt()
            return result

        match = re.match(r'^(?:احذف|امسح) تفضيل(?:ك|ي)?\s*[:：]?\s*(.+)$', text, re.I)
        if match:
            count = DAILY_MEMORY.delete_preference(match.group(1))
            refresh_system_prompt()
            return f'حذفت {count} تفضيل من ذاكرة LOKY اليومية.' if count else 'لم أجد تفضيلًا مطابقًا.'

        if text in ('اعرض تفضيلاتي اليومية', 'اعرض تفضيلات لوكي', 'إيه تفضيلاتي المحفوظة؟'):
            return DAILY_MEMORY.preferences_text()
        if text in ('تقرير تطور لوكي', 'تقرير التطور اليومي', 'اعرض تطورك اليومي', 'تقرير ذاكرة لوكي'):
            return DAILY_MEMORY.report(7)
        if text in ('امسح ذاكرة اليوم', 'امسح متابعة اليوم'):
            cleared = DAILY_MEMORY.clear_day()
            refresh_system_prompt()
            return 'مسحت أهداف وملاحظات وإحصاءات اليوم فقط، واحتفظت بالتفضيلات الدائمة.' if cleared else 'لا توجد بيانات مسجلة لليوم.'
        if text in ('ذاكرة لوكي اليومية إيقاف', 'أوقف التعلم اليومي'):
            DAILY_MEMORY.set_enabled(False)
            refresh_system_prompt()
            return 'أوقفت التكيّف اليومي. لن أسجل إحصاءات الرسائل أو أستخدم سياق التفضيلات اليومية حتى تعيد تشغيله.'
        if text in ('ذاكرة لوكي اليومية تشغيل', 'شغّل التعلم اليومي'):
            DAILY_MEMORY.set_enabled(True)
            refresh_system_prompt()
            return 'فعّلت التكيّف اليومي. سأحفظ التفضيلات التي تطلب حفظها صراحةً، وأرقام تفاعل مختصرة فقط.'

        if text in ('الذاكرة المستمرة تشغيل', 'فعّل الذاكرة الدلالية التلقائية', 'شغّل ذاكرة LUNA المستمرة'):
            PARTIAL_FEATURES.state['memory_auto_consent'] = True
            PARTIAL_FEATURES._save()
            return 'فعّلت الذاكرة الدلالية المستمرة. سأحفظ سياق المحادثات وأسترجعه تلقائيًا في الجلسات القادمة؛ يمكنك إيقافها من الإعدادات أو بقول: الذاكرة المستمرة إيقاف.'

        if text in ('الذاكرة المستمرة إيقاف', 'أوقف الذاكرة الدلالية التلقائية', 'أوقف ذاكرة LUNA المستمرة'):
            PARTIAL_FEATURES.state['memory_auto_consent'] = False
            PARTIAL_FEATURES._save()
            return 'أوقفت الحفظ والاسترجاع التلقائيين. لم أحذف الذكريات السابقة؛ تظل محفوظة كما هي ولا أستخدمها تلقائيًا حتى تعيد التفعيل.'
    except DailyMemoryError as error:
        return str(error)
    except Exception as error:
        LOK.audit('daily_memory_command_error', {'error': str(error)[:250]})
        return 'حصل خطأ أثناء تحديث الذاكرة اليومية؛ لم أغيّر ملف الذاكرة يدويًا.'
    return None


def handle_provider_status_command(message):
    text = str(message or '').strip()
    if text not in ('حالة مزودي الذكاء', 'حالة مزودي النماذج', 'اعرض حالة النماذج'):
        return None
    rows = [f"المزود الأساسي: {MODEL_ROUTER.provider} — {MODEL_ROUTER.model}"]
    rows.append('حالة المفتاح الأساسي: ' + ('موجود — الاتصال لم يُختبر' if MODEL_ROUTER.api_key() else 'غير مضبوط'))
    rows.append('المزودون الاحتياطيون:')
    if not MODEL_ROUTER.fallbacks:
        rows.append('- لا يوجد')
    for provider in MODEL_ROUTER.fallbacks:
        if provider == 'ollama':
            ready = True
            model = MODEL_ROUTER._model_for(provider)
        else:
            env_name = MODEL_ROUTER.KEY_ENVS.get(provider, '')
            ready = bool(os.getenv(env_name, '').strip())
            model = MODEL_ROUTER._model_for(provider)
        if provider == 'ollama':
            state = 'خدمة محلية مُهيأة — لم يُختبر تشغيل الخادم'
        else:
            state = 'المفتاح موجود — الاتصال لم يُختبر' if ready else 'يحتاج إعداد مفتاح'
        rows.append(f"- {provider} ({model}): {state}")
    rows.append('')
    rows.append(MEDIA_STUDY.image_status_text())
    return '\n'.join(rows)


def handle_error_log_command(message):
    text = str(message or '').strip()
    if text not in ('اعرض سجل الأخطاء', 'سجل الأخطاء', 'اعرض الأخطاء'):
        return None
    return read_error_log(BASE_DIR / 'logs')


def handle_memory_command(message):
    text = message.strip()
    patterns = [r'^(?:يا لوك(?:ي)?[،, ]*)?(?:احفظ|سجل|خزن|افتكر)\s+(?:إن|أن|ان)?\s*(.+)$', r'^(?:يا لوك(?:ي)?[،, ]*)?عايزك تفتكر\s+(.+)$']
    for pattern in patterns:
        m = re.match(pattern, text, re.I)
        if m: return save_memory(m.group(1))
    m = re.match(r'^(?:يا لوك(?:ي)?[،, ]*)?(?:امسح|احذف)\s+(?:من ذاكرتك\s*)?(.+)$', text, re.I)
    if m: return delete_memory(m.group(1))
    if text in ('اعرض ذاكرتك','اعرض الذاكرة','ماذا تتذكر عني','إيه اللي فاكره عني','ايه اللي فاكره عني'):
        return get_memory_text()
    return None


def _parse_study_answers(raw):
    """Parse quiz answers: "أ،ب،ج،د" or numbered/mixed "1=ب; 2=أ+ج; 3=صح; 4=مصطلح".

    Numbered items keep their question number, so "3=صح" alone answers question 3 and
    skipped questions stay None instead of shifting every later answer.
    """
    raw = str(raw or '').strip()
    if not raw:
        return []
    letters = {'أ': 0, 'ا': 0, 'a': 0, 'ب': 1, 'b': 1, 'ج': 2, 'c': 2, 'د': 3, 'd': 3,
               'هـ': 4, 'ه': 4, 'e': 4, 'و': 5, 'f': 5,
               '1': 0, '2': 1, '3': 2, '4': 3, '5': 4, '6': 5}   # option numbers, e.g. "1=2" = Q1 → option 2

    def convert(item):
        item = item.strip()
        if '+' in item:
            return [letters.get(x.strip().casefold(), x.strip()) for x in item.split('+') if x.strip()]
        key = item.casefold()
        return letters[key] if key in letters else item

    numbered = list(re.finditer(r'(?:^|[\s;؛,،\n])(\d{1,2})\s*[=:.)\-]\s*(.*?)(?=(?:[\s;؛,،\n]+\d{1,2}\s*[=:.)\-])|$)', raw, re.S))
    if numbered:
        slots = {}
        for match in numbered:
            value = match.group(2).strip(' ;؛,،\n\t')
            if value:
                slots[int(match.group(1))] = convert(value)
        if slots:
            return [slots.get(i) for i in range(1, max(slots) + 1)]
    if not re.search(r'[;؛\n]', raw):
        return parse_mcq_answers(raw)
    return [convert(part) for part in re.split(r'[;؛\n]+', raw) if part.strip()]
