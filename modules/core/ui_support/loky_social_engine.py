"""Catalog feature: LOKY-156 (LOKY Social Intelligence).

LOKY Social Personality Engine (V5 الموحّد).

محاكاة أسلوب اجتماعي بيتكيف مع الحوار — مش مشاعر بشرية حقيقية، والمحرك بيقولها بصراحة لو اتسأل.

القدرات:
 1. حالة اجتماعية بتتكيف مع مجرى الحوار (classify → توجيه للنموذج لكل رسالة).
 2. التقمص التمثيلي: لو اتشتم بهزار يرد بمزاح («إيه يا عم، أنا زعلت منك 😂»).
 3. المصالحة، 4. الفرح بالأخبار الحلوة، 5. التعاطف لما يلاقيك متضايق.
 6. تمييز الهزار من الإهانة الجدية قدر الإمكان.
 7. تعلّم أسلوبك (عامية مصرية، إيموجي، طول الرسائل) بعدّادات محلية فقط — من غير تخزين نص رسائلك.
 8-9. مبادرة اختيارية + اطمئنان دوري في مواعيد تحددها (مقفولة افتراضيًا، وتتوقف بأمر واحد).
10. متابعة أحداث طلبت منه يتابعها («تابع معايا مقابلة الشغل بعد 3 ايام»).

منطق Python صرف بدون Qt. الحالة بتتحفظ في lok_data/social_settings.json (كتابة ذرّية).
الواجهة القديمة (command / guidance / observe / due_checkin) كما هي، واتضاف عليها الباقي.
"""
from __future__ import annotations

import copy
import json
import re
import threading
import uuid
from datetime import datetime, timedelta
from pathlib import Path

HONESTY = ("دي محاكاة لشخصية اجتماعية وأسلوب تفاعل، مش مشاعر بشرية حقيقية؛ لو اتسألت بصراحة قول كده بلطف. "
           "لا تخترع أحداثًا حصلت للمستخدم ولا تدّعي معلومات لا تعرفها.")

_DIAC = re.compile(r"[\u064b-\u065f\u0670\u0640]")


def norm(text: str) -> str:
    t = _DIAC.sub("", str(text or "").lower())
    t = t.translate(str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"}))
    return t.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))


# ---------------------------------------------------------------- تصنيف الرسالة
_INSULT = re.compile(r"\b(?:غبي|غبيه|حمار|حماره|فاشل|تافه|بايظ|هبل|هبله|عبيط|عبيطه|زفت|خرا|وحش|مش\s*نافع|"
                     r"بتاع\s*ايه|مفيش\s*فايده|stupid|idiot|dumb|useless|trash)\b")
_STRONG = re.compile(r"(?:ابن\s*ال|يلعن|اخرس|اقفل\s*بوقك|كسم|شرموط|متناك|fuck|shit|bitch)")
_BANTER = re.compile(r"(?:😂|🤣|😅|😜|😹|😆|ههه|هههه|هاها|lol|lmao|يا\s*عم|يا\s*لوكي|يا\s*ليو|يا\s*صاحبي|يا\s*معلم|يا\s*باشا|بهزر|هزار|مزاح)")
_RECONCILE = re.compile(r"(?:سامحني|سماحه|سامحتك|متزعلش|ماتزعلش|متزعل|ما\s*تزعل|انت\s*صاحبي|انا\s*اسف|اسف\s*يا|اسفين|"
                        r"حقك\s*عليا|صالحنا|نصطلح|مش\s*قصدي|sorry|my\s*bad)")
_JOY = re.compile(r"(?:نجحت|اتقبلت|اتعينت|خدت\s*الوظيفه|اشتغلت|فرحان|فرحانه|مبسوط|مبسوطه|سعيد|الحمد\s*لله|"
                  r"خلصت|خلصنا|مبروك|حققت|كسبت|اخيرا|جبت\s*(?:ال)?درجه|اتخطبت|اتجوزت|اتخرجت|🎉|🥳|🎊)")
_SAD = re.compile(r"(?:زهقان|زهقانه|متضايق|متضايقه|مضايق|حزين|حزينه|مخنوق|مخنوقه|تعبان|تعبانه|قلقان|قلقانه|"
                  r"مضغوط|مضغوطه|مكتئب|وحيد|مش\s*قادر|زهقت|اتخنقت|ضايق|يأست|يئست|محبط|محبطه|😢|😭|😞|💔|"
                  r"مش\s*كويس|مش\s*مرتاح|خايف|خايفه|توتر|متوتر|متوترة)")
_GREET = re.compile(r"^(?:ا?هلا|مرحبا|صباح\s*(?:ال)?(?:خير|فل|نور)|مساء\s*(?:ال)?(?:خير|نور|فل)|ازيك|عامل\s*ايه|"
                    r"السلام\s*عليكم|هاي|hi|hello)\b")


def classify(text: str) -> dict:
    t = norm(text)
    out = {"kind": "neutral", "intensity": 0}
    if not t.strip():
        return out
    insult, strong = _INSULT.search(t), _STRONG.search(t)
    banter = _BANTER.search(str(text)) or _BANTER.search(t)
    if strong or (insult and not banter):
        # إهانة بلا علامات هزار (أو شتيمة قوية) = جدّي، غالبًا المستخدم متضايق
        count = len(_INSULT.findall(t)) + (2 if strong else 0)
        out.update(kind="serious_insult", intensity=min(3, count))
        if strong and banter and not re.search(r"!{2,}|[A-Z]{4,}", str(text)):
            out.update(kind="banter_insult", intensity=1)   # شتيمة خفيفة بين الأصحاب مع ضحك
        return out
    if insult and banter:
        out.update(kind="banter_insult", intensity=1)
        return out
    if _RECONCILE.search(t):
        out.update(kind="reconcile", intensity=1)
        return out
    if _SAD.search(t):
        out.update(kind="sad", intensity=2 if re.search(r"مكتئب|مش\s*قادر|يأست|يئست|💔", t) else 1)
        return out
    if _JOY.search(t):
        out.update(kind="joy", intensity=1)
        return out
    if _GREET.search(t.strip()):
        out.update(kind="greeting", intensity=0)
    return out


_GUIDE = {
    "banter_insult": "المستخدم بيهزر معاك. رد بمزاح مصري خفيف وتمثيل زعل لطيف (مثل: «إيه يا عم، أنا زعلت منك 😂 خمس دقايق بس!») من غير جرح، وبعدين كمّل مساعدته لو طلب حاجة.",
    "serious_insult": "الإهانة دي شكلها جدّية أو المستخدم متضايق فعلًا. ما تهزرش ولا تتريق ولا ترد بإهانة. اهدى، اعترف باللي ضايقه لو واضح، واسأله بلطف إيه اللي حصل أو إيه اللي مش عاجبه، وصلّح غلطتك لو فيه غلطة.",
    "reconcile": "المستخدم بيصالحك. رد بطريقة مرحة وإيجابية وخفيفة (مثل: «خلاص سامحتك 😂❤️») وارجع للطبيعي بسرعة، واسأله عن يومه أو كمّل اللي كنتم فيه.",
    "joy": "المستخدم عنده خبر حلو. اتفاعل معاه بفرح لطيف (تهنئة قصيرة وسؤال عن التفاصيل)، من غير مبالغة.",
    "sad": "المستخدم شكله متضايق أو متعب. لاحظ ده بلطف، اعترف بشعوره بجملة قصيرة من غير تضخيم، واسأله لو عايز يحكي أو اعرض مساعدة عملية صغيرة. من غير نصايح جاهزة طويلة ولا إيجابية مصطنعة. لو الكلام فيه خطر على سلامته، شجّعه يتواصل مع شخص قريب أو جهة مختصة.",
    "greeting": "رد على التحية بدفء وبأسلوبه هو، وبلمسة خفيفة.",
}

_EGY = re.compile(r"(?:ازاي|ايه|دلوقتي|عايز|عاوز|كده|بقى|يا\s*عم|ده|دي|مش|فين|ليه|لسه|برضو|اهو|خالص|قوي|اوي|حبيبي)")
_EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")


def observe_style(text: str, state: dict) -> None:
    """اتعلّم أسلوب المستخدم (عدّادات محلية فقط، بدون تخزين نص الرسائل)."""
    st = state.setdefault("style", {"n": 0, "emoji": 0, "egy": 0, "laugh": 0, "chars": 0, "short": 0})
    t = norm(text)
    if not t.strip():
        return
    st["n"] += 1
    st["emoji"] += 1 if _EMOJI.search(str(text)) else 0
    st["egy"] += 1 if _EGY.search(t) else 0
    st["laugh"] += 1 if _BANTER.search(str(text)) else 0
    st["chars"] += min(len(t), 400)
    st["short"] += 1 if len(t) <= 40 else 0


def style_guidance(state: dict) -> str:
    st = state.get("style") or {}
    n = st.get("n", 0)
    if n < 8:
        return ""
    bits = []
    if st["egy"] / n >= 0.35:
        bits.append("بيتكلم عامية مصرية، فخلّي كلامك عامية مصرية بسيطة")
    if st["emoji"] / n >= 0.25:
        bits.append("بيستخدم إيموجي كتير، فاستخدم إيموجي بشكل خفيف")
    elif st["emoji"] / n <= 0.05:
        bits.append("نادرًا بيستخدم إيموجي، فقلّلها")
    if st["short"] / n >= 0.6:
        bits.append("رسائله قصيرة، فخلّي ردودك مختصرة")
    elif st["chars"] / n >= 160:
        bits.append("بيكتب بتفصيل، فمسموح بردود أوسع")
    if st["laugh"] / n >= 0.2:
        bits.append("بيحب الهزار")
    return ("أسلوب المستخدم (اتعلمته من كلامه): " + "، ".join(bits) + ".") if bits else ""


# ---------------------------------------------------------------- الوقت
def parse_time(text: str, default_pm: bool = False) -> str | None:
    t = norm(text)
    m = re.search(r"(\d{1,2})(?::(\d{2}))?\s*(صباحا|الصبح|مساء|بالليل|الليل|العصر|بعد\s*الظهر|am|pm)?", t)
    if not m:
        return None
    h, mi, suffix = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "")
    if h > 24 or mi > 59:
        return None
    pm = suffix in ("مساء", "بالليل", "الليل", "العصر", "pm") or suffix.startswith("بعد")
    am = suffix in ("صباحا", "الصبح", "am")
    if pm and h < 12:
        h += 12
    elif am and h == 12:
        h = 0
    elif not suffix and default_pm and 1 <= h <= 11:
        h += 12                       # من غير «صباحًا/مساءً»: المواعيد دي غالبًا بالليل (8 -> 20:00)
    h %= 24
    return f"{h:02d}:{mi:02d}"


def _minutes(hhmm: str) -> int:
    h, m = str(hhmm).split(":")
    return int(h) * 60 + int(m)


def in_quiet_hours(now: datetime, start: str, end: str) -> bool:
    try:
        s, e, cur = _minutes(start), _minutes(end), now.hour * 60 + now.minute
    except (ValueError, AttributeError):
        return False
    if s == e:
        return False
    return (s <= cur < e) if s < e else (cur >= s or cur < e)   # ممكن يعدّي منتصف الليل


def _due_from(text: str, now: datetime) -> datetime:
    t = norm(text)
    days = 1
    due_time = parse_time(re.sub(r"بعد\s*\d+\s*\S+", "", t)) if re.search(r"الساعه|\d:\d", t) else None
    m = re.search(r"بعد\s*(\d{1,3})\s*(يوم|ايام|اسبوع|اسابيع|ساعه|ساعات)", t)
    if m:
        n, unit = int(m.group(1)), m.group(2)
        if unit.startswith("ساع"):
            return now + timedelta(hours=n)
        days = n * (7 if unit.startswith("اسبوع") or unit.startswith("اسابيع") else 1)
    elif re.search(r"بعد\s*بكره|بعد\s*غد", t):
        days = 2
    elif re.search(r"النهارده|النهارد[هة]|اليوم", t):
        days = 0
    base = (now + timedelta(days=days)).replace(second=0, microsecond=0)
    hh, mm = map(int, (due_time or "18:00").split(":"))
    due = base.replace(hour=hh, minute=mm)
    if due <= now:
        due += timedelta(days=1)
    return due


_CHECKINS = ["عامل إيه النهارده؟ أخبار يومك إيه؟ 😊", "إزيك؟ يومك ماشي إزاي؟ لو عايز تحكي أنا سامعك.",
             "مساء الخير يا صاحبي، يومك كان عامل إيه؟"]
_FOLLOWUP_STRIP = r"\s*(?:بعد\s*\d+\s*\S+|بكره|بكرة|بعد\s*بكره|النهارده|الساعة\s*\S+.*)$"


class SocialPersonalityEngine:
    DEFAULT = {"enabled": True, "playful_reactions": True, "checkins_enabled": False,
               "checkin_times": ["19:00"], "checkin_times_user_set": False,
               "quiet_start": "22:00", "quiet_end": "08:00",
               "last_checkin_date": "", "last_checkin": {}, "last_topic": "", "last_user_activity": "",
               "followups": [], "style": {"n": 0, "emoji": 0, "egy": 0, "laugh": 0, "chars": 0, "short": 0}}
    CHECKIN_WINDOW = timedelta(hours=2)

    def __init__(self, root):
        self.path = Path(root) / 'lok_data' / 'social_settings.json'
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self.state = self._load()

    # ----- التخزين -----
    def _load(self):
        state = copy.deepcopy(self.DEFAULT)
        try:
            raw = json.loads(self.path.read_text(encoding='utf-8'))
            if isinstance(raw, dict):
                state.update(raw)
        except Exception:
            pass
        if not isinstance(state.get("followups"), list):
            state["followups"] = []
        if not isinstance(state.get("last_checkin"), dict):
            state["last_checkin"] = {}
        if not isinstance(state.get("style"), dict):
            state["style"] = copy.deepcopy(self.DEFAULT["style"])
        if not isinstance(state.get("checkin_times"), list):
            state["checkin_times"] = list(self.DEFAULT["checkin_times"])
        return state

    def save(self):
        with self._lock:
            tmp = self.path.with_suffix('.tmp')
            tmp.write_text(json.dumps(self.state, ensure_ascii=False, indent=2), encoding='utf-8')
            tmp.replace(self.path)

    # ----- التوجيه للنموذج -----
    def guidance(self):
        s = self.state
        if not s.get('enabled', True):
            return 'الشخصية الاجتماعية متوقفة؛ استخدم أسلوبًا طبيعيًا ومحترمًا.'
        return ('الشخصية الاجتماعية: تكلم بالمصرية الودودة، وافهم المزاح من السياق. '
                'لو المستخدم يمزح بإهانة خفيفة، رد بتقمص تمثيلي لطيف ومختصر دون عدوان أو تأنيب. '
                'لو يصالحك، اقبل المصالحة بمرح. لو يشارك خبرًا سعيدًا، شاركه الفرحة؛ ولو متضايق، تعاطف ثم ساعد. '
                'لا تدّعِ امتلاك مشاعر بشرية حقيقية أو احتياجًا للمستخدم، ولا تضغط عليه ليستمر في الحديث. '
                'لا تكرر السؤال عن أخباره في كل رد، ولا تفترض أحداثًا لم يخبرك بها. اجعل المبادرة اختيارية وفق إعدادات check-ins.')

    def message_guidance(self, text: str) -> str:
        """سطر توجيه خاص بالرسالة الحالية (تصنيف الحالة + أسلوب المستخدم). '' لو متوقفة أو الحالة عادية."""
        with self._lock:
            if not self.state.get('enabled', True):
                return ""
            parts = []
            kind = classify(text)["kind"]
            if kind in _GUIDE and (self.state.get('playful_reactions', True) or kind not in ("banter_insult", "reconcile")):
                parts.append(_GUIDE[kind])
            style = style_guidance(self.state)
            if style:
                parts.append(style)
            if not parts:
                return ""
            return "[توجيه اجتماعي من ليو: " + " ".join(parts) + " " + HONESTY + "]"

    def observe(self, text):
        t = str(text or '').strip()
        if not t:
            return
        with self._lock:
            self.state['last_user_activity'] = datetime.now().isoformat(timespec='seconds')
            observe_style(t, self.state)
            # Store only a short, non-sensitive topic hint when explicitly conversational.
            if re.search(r'(?:بذاكر|شغل|مشروع|امتحان|مذاكرة|سفر|تمرين)', t, re.I):
                self.state['last_topic'] = t[:120]
            try:
                self.save()
            except OSError:
                pass

    # ----- الأوامر -----
    def command(self, text, now=None):
        now = now or datetime.now()
        raw = str(text or '').strip()
        t = raw.lower()
        with self._lock:
            if t in ('شغل الشخصية الاجتماعية', 'فعّل الشخصية الاجتماعية', 'فعل الشخصية الاجتماعية'):
                self.state['enabled'] = True; self.save()
                return 'رجعت الشخصية الاجتماعية تشتغل. (محاكاة أسلوب تفاعل بتتكيف مع كلامك، مش مشاعر بشرية حقيقية.)'
            if t in ('اقفل الشخصية الاجتماعية', 'أوقف الشخصية الاجتماعية', 'وقف الشخصية الاجتماعية'):
                self.state['enabled'] = False; self.save()
                return 'وقفت الشخصية الاجتماعية. تقدر ترجعها وقت ما تحب.'
            if t in ('فعّل الاطمئنان اليومي', 'فعل الاطمئنان اليومي', 'شغل الاطمئنان اليومي'):
                self.state['checkins_enabled'] = True; self.save()
                return ('فعّلت رسائل الاطمئنان اليومية بإذنك. ميعادها الحالي: '
                        + '، '.join(self.state.get('checkin_times') or ['19:00'])
                        + ' وتقدر تغيّره: «ميعاد الاطمئنان 19:30». لإيقافها: «وقف الاطمئنان اليومي».')
            if t in ('أوقف الاطمئنان اليومي', 'اقفل الاطمئنان اليومي', 'وقف الاطمئنان اليومي'):
                self.state['checkins_enabled'] = False; self.save()
                return 'أوقفت رسائل الاطمئنان اليومية.'
            m = re.match(r'^(?:ميعاد الاطمئنان|وقت الاطمئنان)\s+(\d{1,2}):(\d{2})$', t)
            if m:
                h, mi = map(int, m.groups())
                if h > 23 or mi > 59:
                    return 'الوقت غير صحيح. اكتب مثلًا: ميعاد الاطمئنان 19:30.'
                self.state['checkin_times'] = [f'{h:02d}:{mi:02d}']
                self.state['checkin_times_user_set'] = True
                self.save()
                return f'تمام، ميعاد الاطمئنان بقى {h:02d}:{mi:02d}.'
            if t in ('إعدادات الشخصية الاجتماعية', 'اعدادات الشخصية الاجتماعية', 'حالة الاطمئنان'):
                return self.describe()
            answer = self._extra_command(raw, now)
            if answer is not None:
                self.save()
            return answer

    def _extra_command(self, raw: str, now: datetime):
        s = self.state
        t = norm(raw).strip()
        if re.match(r"^(?:وقف|اقفل|عطل|ايقاف)\s+(?:ال)?شخصيه\s+(?:ال)?اجتماعيه$", t):
            s["enabled"] = False
            return "وقفت الشخصية الاجتماعية. هرد بأسلوب عادي. لتشغيلها: «فعّل الشخصية الاجتماعية»."
        if re.match(r"^(?:فعل|شغل|ابدا)\s+(?:ال)?شخصيه\s+(?:ال)?اجتماعيه$", t):
            s["enabled"] = True
            return "تمام 😄 الشخصية الاجتماعية شغالة (أسلوب تفاعل بيتكيف مع كلامك، مش مشاعر بشرية حقيقية)."
        if re.match(r"^(?:وقف|اقفل|عطل|ايقاف)\s+(?:ال)?(?:مبادره|اطمئنان|مبادرات)$", t):
            s["checkins_enabled"] = False
            return "وقفت المبادرة بالكلام. مش هبدأ محادثة من نفسي. لتشغيلها: «فعّل المبادرة»."
        if re.match(r"^(?:فعل|شغل)\s+(?:ال)?(?:مبادره|اطمئنان|مبادرات)$", t):
            s["checkins_enabled"] = True
            return "تمام، فعّلت المبادرة بإذنك. تقدر توقفها في أي وقت: «وقف المبادرة». ميعاد الاطمئنان: " + "، ".join(s["checkin_times"])
        m = re.match(r"^(?:اسالني|اطمن\s*عليا|اطمن\s*علي)\s*(?:عن\s*(?:يومي|اخباري|حالي))?\s*(.*)$", t)
        if m and re.search(r"\d", m.group(1)):
            hhmm = parse_time(m.group(1), default_pm=True)
            if not hhmm:
                return "مفهمتش الميعاد. اكتب مثلًا: «اسألني عن يومي الساعة 8 مساء»."
            if not s.get("checkin_times_user_set"):
                s["checkin_times"] = [hhmm]            # أول ميعاد يختاره المستخدم يشيل الافتراضي
                s["checkin_times_user_set"] = True
            elif hhmm not in s["checkin_times"]:
                s["checkin_times"] = sorted(s["checkin_times"] + [hhmm])[:4]
            s["checkins_enabled"] = True
            return (f"تمام، هسألك عن يومك الساعة {hhmm} (بإذنك). مواعيدك: {', '.join(s['checkin_times'])}. "
                    "لإيقافها: «وقف المبادرة».")
        if re.match(r"^(?:امسح|الغ|الغي)\s+(?:مواعيد\s*)?(?:ال)?اطمئنان$", t):
            s["checkin_times"] = []
            s["checkin_times_user_set"] = True
            return "مسحت مواعيد الاطمئنان."
        m = re.match(r"^(?:ممكن\s+)?(?:(?:تابع|تابعي)\s+(?:معايا|معاي|لي)|فكرني\s+اسالك(?:\s+عن)?|اسالني\s+بعدين\s+عن|"
                     r"افتكر\s+تسالني\s+عن)\s+(?P<topic>.+)$", t)
        if m:
            topic_norm = m.group("topic").strip()
            skipped = len(t[:m.start("topic")].split())      # عدد كلمات البادئة -> نشيلها من النص الأصلي
            original = " ".join(str(raw).split()[skipped:]).strip()
            topic = re.sub(_FOLLOWUP_STRIP, "", original).strip(" .،") or original
            due = _due_from(topic_norm, now)
            item = {"id": uuid.uuid4().hex[:6], "topic": topic[:160], "created": now.isoformat(timespec="minutes"),
                    "due": due.isoformat(timespec="minutes"), "asked": False}
            s["followups"].append(item)
            s["followups"] = s["followups"][-30:]
            return (f"تمام، هتابع معاك «{item['topic']}» وهسألك عنه {due:%Y-%m-%d} الساعة {due:%H:%M}. "
                    "لو مش عايز المتابعات: «الغ متابعة <رقم>».")
        if re.match(r"^(?:اعرض|عرض|ايه)\s+(?:ال)?متابعات", t):
            items = [f for f in s["followups"] if not f["asked"]]
            if not items:
                return "مفيش متابعات مستنية."
            return "متابعاتي معاك:\n" + "\n".join(f"{i}. {f['topic']} — {f['due'].replace('T', ' ')}" for i, f in enumerate(items, 1))
        m = re.match(r"^(?:الغ|الغي|امسح|خلص)\s+متابعه\s+(\d+)$", t)
        if m:
            items = [f for f in s["followups"] if not f["asked"]]
            idx = int(m.group(1)) - 1
            if 0 <= idx < len(items):
                s["followups"] = [f for f in s["followups"] if f["id"] != items[idx]["id"]]
                return "تمام، شلت المتابعة دي."
            return "رقم المتابعة مش موجود."
        if re.match(r"^(?:اعرض|عرض)\s+(?:ال)?(?:شخصيه\s+(?:ال)?اجتماعيه|اعدادات\s*(?:ال)?اجتماعي\w*)$", t):
            return self.describe()
        return None

    def describe(self) -> str:
        s = self.state
        return ('الشخصية الاجتماعية: ' + ('شغالة' if s['enabled'] else 'متوقفة') + '\n'
                + 'الاطمئنان اليومي: ' + ('شغال' if s['checkins_enabled'] else 'متوقف') + '\n'
                + 'المواعيد: ' + (', '.join(s.get('checkin_times') or []) or 'لا يوجد') + '\n'
                + f"متابعات مستنية: {sum(1 for f in s['followups'] if not f['asked'])}")

    # ----- المبادرة (بإذن) -----
    def _checkin_due_times(self, now: datetime, quiet=None) -> list[str]:
        s = self.state
        if not s.get('enabled') or not s.get('checkins_enabled'):
            return []
        today = now.strftime("%Y-%m-%d")
        q = quiet if quiet is not None else (s.get('quiet_start', '22:00'), s.get('quiet_end', '08:00'))
        due = []
        for hhmm in s.get('checkin_times') or []:
            try:
                slot = now.replace(hour=int(hhmm[:2]), minute=int(hhmm[3:5]), second=0, microsecond=0)
            except (ValueError, TypeError):
                continue
            if s['last_checkin'].get(hhmm) == today:
                continue
            if not (slot <= now <= slot + self.CHECKIN_WINDOW):
                continue
            if q and in_quiet_hours(now, q[0], q[1]):
                continue
            due.append(hhmm)
        return due

    def due_checkin(self, now=None):
        """True مرة واحدة باليوم لكل ميعاد (في نافذة ساعتين بعد الميعاد، وخارج ساعات الهدوء)."""
        now = now or datetime.now()
        with self._lock:
            due = self._checkin_due_times(now)
            if not due:
                return False
            for hhmm in due:
                self.state['last_checkin'][hhmm] = now.strftime("%Y-%m-%d")
            self.state['last_checkin_date'] = now.strftime("%Y-%m-%d")
            self.save()
            return True

    def due_messages(self, now=None, quiet=None) -> list[tuple[str, str]]:
        """رسائل المبادرة المستحقة دلوقتي: [(kind, text)] — فاضية لو المبادرة مقفولة."""
        now = now or datetime.now()
        out: list[tuple[str, str]] = []
        with self._lock:
            s = self.state
            if not (s.get('enabled') and s.get('checkins_enabled')):
                return []
            due = self._checkin_due_times(now, quiet)
            for hhmm in due:
                s['last_checkin'][hhmm] = now.strftime("%Y-%m-%d")
            if due:
                s['last_checkin_date'] = now.strftime("%Y-%m-%d")
                out.append(("checkin", _CHECKINS[now.toordinal() % len(_CHECKINS)]))
            q = quiet if quiet is not None else (s.get('quiet_start', '22:00'), s.get('quiet_end', '08:00'))
            if not (q and in_quiet_hours(now, q[0], q[1])):
                for item in s['followups']:
                    if item.get('asked'):
                        continue
                    try:
                        due_at = datetime.fromisoformat(item['due'])
                    except (ValueError, KeyError):
                        item['asked'] = True
                        continue
                    if now >= due_at:
                        item['asked'] = True
                        out.append(("followup", f"افتكرت إنك طلبت مني أتابع معاك «{item['topic']}» — الموضوع ده وصل لفين؟"))
            if out:
                self.save()
        return out
