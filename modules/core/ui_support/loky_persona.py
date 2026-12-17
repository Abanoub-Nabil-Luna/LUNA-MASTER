"""Personality sliders (TARS-style): humor / bluntness / detail / formality, each 0-100.

They change STYLE only. The honesty guard line is always added so no slider can make LOKY invent facts
or hide uncertainty.
"""
from __future__ import annotations

import re

DEFAULT = {"humor": 30, "bluntness": 50, "detail": 50, "formality": 30}
NAMES = {"مرح": "humor", "دعابة": "humor", "صراحة": "bluntness", "تفصيل": "detail", "رسمية": "formality"}
LABELS = {"humor": "المرح", "bluntness": "الصراحة", "detail": "التفصيل", "formality": "الرسمية"}


def _levels(state: dict) -> dict:
    raw = state.get("persona") if isinstance(state.get("persona"), dict) else {}
    out = dict(DEFAULT)
    for key in DEFAULT:
        try:
            out[key] = max(0, min(100, int(raw.get(key, DEFAULT[key]))))
        except (TypeError, ValueError):
            pass
    return out


def persona_values(state: dict) -> dict:
    """Return a safe, clamped copy of the four persistent personality values."""
    return _levels(state)


def persona_guidance(state: dict) -> str:
    """Translate continuous 0–100 sliders into gradual style guidance.

    The default values deliberately emit no extra prompt text so existing users
    keep the former baseline style until they move a control.
    """
    values = _levels(state)
    lines: list[str] = []

    humor = values["humor"]
    if humor != DEFAULT["humor"]:
        if humor <= 20:
            lines.append("ابقَ جادًا تمامًا ولا تستخدم الدعابة.")
        elif humor <= 40:
            lines.append("استخدم لمسة دعابة خفيفة ونادرة عندما تلائم السياق.")
        elif humor <= 60:
            lines.append("وازن بين الجدية وخفة الظل، ولا تفتعل النكات.")
        elif humor <= 80:
            lines.append("استخدم دعابة مصرية خفيفة بشكل متكرر عندما تلائم السياق.")
        else:
            lines.append("استخدم دعابة مصرية مرحة وواضحة كثيرًا دون تهكم جارح أو إضعاف الدقة.")

    bluntness = values["bluntness"]
    if bluntness != DEFAULT["bluntness"]:
        if bluntness <= 20:
            lines.append("قدّم النقد بأقصى قدر من اللطف والتحفظ، وابدأ بما يمكن تحسينه.")
        elif bluntness <= 40:
            lines.append("كن لطيفًا ودبلوماسيًا مع توضيح الملاحظات بهدوء.")
        elif bluntness <= 60:
            lines.append("كن صريحًا ومتوازنًا، مع احترام مشاعر الطرف الآخر.")
        elif bluntness <= 80:
            lines.append("كن مباشرًا وواضحًا في الرأي والعيوب دون قسوة.")
        else:
            lines.append("كن شديد الصراحة ومباشرًا، واذكر العيوب بوضوح مع الحفاظ على الاحترام.")

    detail = values["detail"]
    if detail != DEFAULT["detail"]:
        if detail <= 20:
            lines.append("اختصر جدًا في إجابات قصيرة ومباشرة ما لم يطلب المستخدم التوسع.")
        elif detail <= 40:
            lines.append("قدّم إجابات موجزة مع أهم النقاط فقط.")
        elif detail <= 60:
            lines.append("استخدم تفصيلًا متوسطًا ومنظمًا بحسب صعوبة السؤال.")
        elif detail <= 80:
            lines.append("اشرح بتفصيل جيد مع خطوات أو مثال عند الحاجة.")
        else:
            lines.append("قدّم شرحًا عميقًا ومنظمًا وأمثلة وخطوات عملية عندما يفيد ذلك.")

    formality = values["formality"]
    if formality != DEFAULT["formality"]:
        if formality <= 20:
            lines.append("تحدث بالعامية المصرية الطبيعية والبسيطة.")
        elif formality <= 40:
            lines.append("استخدم عامية مصرية مهذبة مع وضوح المصطلحات.")
        elif formality <= 60:
            lines.append("استخدم لغة عربية سهلة ومحايدة دون تكلف.")
        elif formality <= 80:
            lines.append("استخدم عربية فصحى سلسة ومنظمة.")
        else:
            lines.append("استخدم عربية فصحى رسمية ودقيقة.")

    if not lines:
        return ""
    return (
        "إعدادات شخصية LUNA (تضبط أسلوب الصياغة فقط): "
        + " ".join(lines)
        + " مهما كانت القيم، لا تخترع معلومات ولا تخفِ عدم اليقين ولا تتجاوز قواعد الأمان."
    )

def describe(state: dict) -> str:
    v = _levels(state)
    rows = [f"- {LABELS[k]}: {v[k]}%" for k in DEFAULT]
    return ("الشخصية الحالية:\n" + "\n".join(rows) +
            "\nللتغيير: «الشخصية مرح 80» أو صراحة / تفصيل / رسمية (من 0 إلى 100). للرجوع: «الشخصية افتراضي».")


def handle_command(text: str, state: dict) -> tuple[str, bool] | None:
    """Return (reply, changed) when ``text`` is a persona command, else None. Mutates ``state`` on change."""
    t = str(text or "").strip()
    m = re.match(r"^(?:ال)?شخصية\s+(مرح|دعابة|صراحة|تفصيل|رسمية)\s+(\d{1,3})\s*%?$", t)
    if m:
        key, value = NAMES[m.group(1)], max(0, min(100, int(m.group(2))))
        persona = dict(_levels(state))
        persona[key] = value
        state["persona"] = persona
        return f"تم. {LABELS[key]} = {value}%.\n\n" + describe(state), True
    if re.match(r"^(?:ال)?شخصية\s+(?:افتراضي|افتراضية|ريسيت|إعادة)$", t):
        state["persona"] = dict(DEFAULT)
        return "رجّعت الشخصية للوضع الافتراضي.\n\n" + describe(state), True
    if re.match(r"^(?:اعرض|عرض)\s+(?:ال)?شخصية$", t):
        return describe(state), False
    return None



def persona_speech_speed(state: dict, rate: str = "-5%") -> float:
    """Apply a subtle, bounded pace adjustment from persisted formality/detail sliders."""
    import re

    match = re.fullmatch(r"\s*([+-]?\d+(?:\.\d+)?)%\s*", str(rate or "-5%"))
    base = 0.95 if not match else 1.0 + float(match.group(1)) / 100.0
    values = persona_values(state if isinstance(state, dict) else {})
    modifier = ((50 - values["formality"]) * 0.0007) + ((50 - values["detail"]) * 0.0003)
    return max(0.85, min(1.20, base * (1.0 + modifier)))

# ------------------------------------------------- ذاكرة الملف الشخصي (النظام 10)
_PERSONA_SOURCE = 'persona_profile'
_PERSONA_KIND = 'user'
_PROFILE_PREFIX = 'تفضيلات شخصية لونا:'


class PersonaMemoryLink:
    """ربط منزلقات الشخصية بالذاكرة الدلالية المشروعة الواحدة (النظام 10).

    الكتابة مقصورة بقائمة بيضاء على أربع قيم معروفة 0-100 بأسماء ثابتة — أي
    مفتاح آخر في الحالة لا يُلمس ولا يُكتب أبدًا. القراءة لاستعادة التفضيلات
    فقط، والتعطيل آمن: بلا ذاكرة تكون الحالة unbound وبلا أي استثناءات.
    """

    KEYS = ('humor', 'bluntness', 'detail', 'formality')

    def __init__(self) -> None:
        self._memory = None
        self.last_sync: str = ''

    def bind(self, memory) -> dict:
        """اربط النسخة الواحدة من الذاكرة (None = فك الربط بأمان)."""
        self._memory = memory
        return {'status': 'bound' if memory is not None else 'unbound'}

    @property
    def memory_bound(self) -> bool:
        return self._memory is not None

    def sync_profile_to_memory(self, state: dict) -> dict:
        """اكتب تفضيلات الشخصية الأربعة المقيّدة كسجل واحد بمصدر صريح."""
        values = persona_values(state if isinstance(state, dict) else {})
        summary = _PROFILE_PREFIX + ' ' + ', '.join(
            f'{LABELS[key]}={values[key]}' for key in self.KEYS)
        if self._memory is None:
            return {'status': 'unbound', 'values': dict(values)}
        try:
            result = self._memory.add(
                summary, kind=_PERSONA_KIND, project='personal',
                source=_PERSONA_SOURCE)
            action = str(result.get('action', ''))
            if action:
                self.last_sync = action
            return {'status': 'ok', 'action': action, 'values': dict(values)}
        except Exception as exc:
            return {'status': 'error', 'error': type(exc).__name__,
                    'values': dict(values)}

    def profile_from_memory(self) -> dict:
        """استعد آخر تفضيلات شخصية مسجلة في الذاكرة (قراءة فقط)."""
        if self._memory is None:
            return {'status': 'unbound'}
        try:
            rows = [item for item in self._memory.search(
                _PROFILE_PREFIX, limit=5, kind=_PERSONA_KIND)
                if isinstance(item, dict) and item.get('source') == _PERSONA_SOURCE]
            if not rows:
                return {'status': 'missing'}
            text = str(rows[0].get('text', ''))
            values: dict[str, int] = {}
            for key in self.KEYS:
                found = re.search(re.escape(LABELS[key]) + r'\s*[:=\-]\s*(\d{1,3})', text)
                if found:
                    values[key] = max(0, min(100, int(found.group(1))))
            if len(values) != len(self.KEYS):
                return {'status': 'unparsable', 'values': values}
            return {'status': 'ok', 'values': values}
        except Exception as exc:
            return {'status': 'error', 'error': type(exc).__name__}


_MEMORY_LINK: 'PersonaMemoryLink | None' = None


def memory_link() -> PersonaMemoryLink:
    """النسخة الواحدة لربط الملف الشخصي بالذاكرة — تُستخدم من ExtraHub."""
    global _MEMORY_LINK
    if _MEMORY_LINK is None:
        _MEMORY_LINK = PersonaMemoryLink()
    return _MEMORY_LINK
