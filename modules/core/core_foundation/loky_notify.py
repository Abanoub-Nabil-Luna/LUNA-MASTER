"""إعدادات إشعارات سطح المكتب: أنواع، أوقات هدوء، خصوصية، ملخص يومي. منطق صرف (بدون Qt)."""
from __future__ import annotations

import re
from datetime import datetime

import loky_focus_mode as FOCUS

CATEGORIES = {
    "welcome": "رسالة الترحيب", "checkin": "الاطمئنان عليك", "reminder": "التذكيرات", "process_done": "انتهاء عمليات الكمبيوتر",
    "error": "تنبيهات الأخطاء", "media_done": "انتهاء توليد صورة أو ملف", "reply": "وصول رد من LUNA", "daily_summary": "الملخص اليومي",
}
# أنواع بتعدّي حتى في ساعات الهدوء (المستخدم هو اللي حدد التذكير بنفسه)
QUIET_EXEMPT = {"reminder"}
_ALIASES = {
    "الترحيب": "welcome", "ترحيب": "welcome", "الاطمئنان": "checkin", "اطمئنان": "checkin", "التذكيرات": "reminder", "تذكيرات": "reminder",
    "العمليات": "process_done", "الاخطاء": "error", "الأخطاء": "error", "اخطاء": "error", "التوليد": "media_done", "الصور": "media_done",
    "الملفات": "media_done", "الردود": "reply", "ردود": "reply", "الملخص": "daily_summary", "الملخص اليومي": "daily_summary",
}


def _norm(t: str) -> str:
    t = re.sub(r"[\u064b-\u065f\u0670\u0640]", "", str(t or "").lower())
    t = t.translate(str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه"}))
    return t.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))


_ALIASES = {_norm(k): v for k, v in _ALIASES.items()}


def settings(state: dict) -> dict:
    cfg = state.setdefault("notifications", {})
    cfg.setdefault("enabled", True)
    cats = cfg.setdefault("categories", {})
    for key in CATEGORIES:
        cats.setdefault(key, key not in ("welcome", "checkin", "daily_summary"))  # الاطمئنان/الملخص بإذنه
    cfg.setdefault("quiet", {"enabled": True, "start": "23:00", "end": "08:00"})
    cfg.setdefault("hide_content", False)
    cfg.setdefault("daily_summary_time", "21:00")
    cfg.setdefault("last_summary", "")
    cfg.setdefault("last_welcome", "")
    return cfg


def _minutes(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def in_quiet(now: datetime, cfg: dict) -> bool:
    q = cfg.get("quiet", {})
    if not q.get("enabled"):
        return False
    s, e, cur = _minutes(q["start"]), _minutes(q["end"]), now.hour * 60 + now.minute
    return (s <= cur < e) if s <= e else (cur >= s or cur < e)


def should_notify(category: str, state: dict, now: datetime | None = None) -> bool:
    cfg = settings(state)
    if not cfg["enabled"] or not cfg["categories"].get(category, True):
        return False
    moment = now or datetime.now()
    if FOCUS.is_active(state, moment):
        focus = FOCUS.settings(state)
        # Focus sessions silence all VEIO toasts by default. User-selected
        # reminders may pass; ordinary quiet-hours exemption does not override focus.
        if category != "reminder" or not bool(focus.get("allow_reminders", False)):
            return False
    if category in QUIET_EXEMPT:
        return True
    return not in_quiet(moment, cfg)


def render(category: str, title: str, body: str, state: dict) -> tuple[str, str]:
    cfg = settings(state)
    if cfg["hide_content"] and category != "welcome":
        return "LUNA", CATEGORIES.get(category, "إشعار جديد") + " — افتح LUNA لعرض التفاصيل."
    return str(title)[:100], str(body)[:240]


def category_for(title: str) -> str:
    """تخمين نوع الإشعار القديم من عنوانه (للتوافق مع النداءات الحالية)."""
    t = _norm(title)
    if re.search(r"خطا|تعذر|فشل|error", t):
        return "error"
    if re.search(r"تذكير", t):
        return "reminder"
    if re.search(r"صور|ملف|توليد|تصدير|مستند", t):
        return "media_done"
    if re.search(r"عمليه|مهمه|كمبيوتر|تنفيذ", t):
        return "process_done"
    return "reply"


def due_events(state: dict, now: datetime | None = None, first_open: bool = False) -> list[tuple[str, str, str]]:
    """إشعارات مستحقة الآن: [(category, title, body)] — ترحيب مرة باليوم، وملخص يومي في ميعاده."""
    now = now or datetime.now()
    cfg = settings(state)
    out = []
    today = now.strftime("%Y-%m-%d")
    if first_open and cfg["last_welcome"] != today:
        cfg["last_welcome"] = today
        out.append(("welcome", "أهلًا بيك 👋", "LUNA جاهزة. قولي أساعدك في إيه النهارده؟"))
    st = cfg["daily_summary_time"]
    if cfg["last_summary"] != today and now.hour * 60 + now.minute >= _minutes(st):
        cfg["last_summary"] = today
        out.append(("daily_summary", "ملخص يومك", "افتح LUNA واكتب «ملخص اليوم» عشان تشوف مهامك وتذكيراتك."))
    return out


def describe(state: dict) -> str:
    cfg = settings(state)
    rows = [f"- {label}: {'مفعّل' if cfg['categories'][k] else 'متوقف'}" for k, label in CATEGORIES.items()]
    q = cfg["quiet"]
    return ("إعدادات الإشعارات (" + ("شغالة" if cfg["enabled"] else "متوقفة") + "):\n" + "\n".join(rows)
            + f"\nساعات الهدوء: {'من ' + q['start'] + ' إلى ' + q['end'] if q['enabled'] else 'متوقفة'}"
            + f"\nمحتوى الإشعار: {'مخفي' if cfg['hide_content'] else 'ظاهر'}"
            + f"\nالملخص اليومي الساعة: {cfg['daily_summary_time']}"
            + f"\nوضع التركيز: {FOCUS.describe(state)}"
            + "\nأوامر: «ابدأ وضع التركيز 25» · «أوقف وضع التركيز» · «اعرض حالة التركيز» · «وقف إشعارات الردود» · «فعّل إشعارات الأخطاء» · «ساعات الهدوء من 11 مساء إلى 8 صباحا» · «اخفي محتوى الإشعارات» · «الملخص اليومي الساعة 9 مساء»")


def handle_command(text: str, state: dict) -> tuple[str, bool] | None:
    from loky_social_engine import parse_time
    t = _norm(text).strip()
    cfg = settings(state)
    if re.match(r"^(?:اعرض|عرض)\s+(?:ال)?(?:اعدادات\s*)?(?:ال)?اشعارات$|^اعدادات\s+(?:ال)?اشعارات$", t):
        return describe(state), False
    if re.match(r"^(?:وقف|اقفل|عطل)\s+(?:كل\s+)?(?:ال)?اشعارات$", t):
        cfg["enabled"] = False; return "وقفت كل الإشعارات.", True
    if re.match(r"^(?:فعل|شغل)\s+(?:كل\s+)?(?:ال)?اشعارات$", t):
        cfg["enabled"] = True; return "الإشعارات شغالة.", True
    m = re.match(r"^(وقف|اقفل|عطل|فعل|شغل)\s+اشعارات\s+(.+)$", t)
    if m:
        key = _ALIASES.get(m.group(2).strip())
        if not key:
            return "نوع الإشعار مش واضح. الأنواع: " + "، ".join(CATEGORIES.values()), False
        cfg["categories"][key] = m.group(1) in ("فعل", "شغل")
        return f"{'فعّلت' if cfg['categories'][key] else 'وقفت'} إشعارات «{CATEGORIES[key]}».", True
    m = re.match(r"^ساعات\s+(?:ال)?هدوء\s+من\s+(.+?)\s+(?:الي|الى|ل)\s+(.+)$", t)
    if m:
        a, b = parse_time(m.group(1), default_pm=True), parse_time(m.group(2))
        if not a or not b:
            return "مفهمتش المواعيد. مثال: «ساعات الهدوء من 11 مساء إلى 8 صباحا».", False
        cfg["quiet"] = {"enabled": True, "start": a, "end": b}
        return f"تمام، ساعات الهدوء من {a} إلى {b} (التذكيرات بس هتعدّي).", True
    if re.match(r"^(?:وقف|الغ|الغي)\s+ساعات\s+(?:ال)?هدوء$", t):
        cfg["quiet"]["enabled"] = False; return "وقفت ساعات الهدوء.", True
    if re.match(r"^(?:اخفي|اخف|خبي)\s+محتوي\s+(?:ال)?اشعارات$|^(?:اخفي|اخف|خبي)\s+محتوى\s+(?:ال)?اشعارات$", t):
        cfg["hide_content"] = True; return "تمام، الإشعارات هتظهر من غير محتوى الرسالة (خصوصية).", True
    if re.match(r"^(?:اظهر|اعرض)\s+محتو[يى]\s+(?:ال)?اشعارات$", t):
        cfg["hide_content"] = False; return "الإشعارات هتظهر بمحتواها.", True
    m = re.match(r"^(?:ال)?ملخص\s+(?:ال)?يومي\s+(?:الساعه|الساعة)?\s*(.+)$", t)
    if m:
        hhmm = parse_time(m.group(1), default_pm=True)
        if not hhmm:
            return "مفهمتش الميعاد. مثال: «الملخص اليومي الساعة 9 مساء».", False
        cfg["daily_summary_time"] = hhmm; cfg["categories"]["daily_summary"] = True; cfg["last_summary"] = ""
        return f"هبعتلك ملخص يومي الساعة {hhmm}.", True
    return None
