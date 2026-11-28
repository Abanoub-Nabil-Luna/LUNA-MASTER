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


def persona_guidance(state: dict) -> str:
    v = _levels(state)
    lines = []
    if v["humor"] >= 75:
        lines.append("استخدم دعابة خفيفة كثيرًا بأسلوب مصري مرح، دون التقليل من دقة الإجابة.")
    elif v["humor"] <= 25:
        lines.append("ابقَ جادًا ولا تمزح.")
    if v["bluntness"] >= 75:
        lines.append("كن مباشرًا وصريحًا جدًا: قل رأيك وعيوب الفكرة بوضوح وبلا مجاملة، مع الاحترام.")
    elif v["bluntness"] <= 25:
        lines.append("كن لطيفًا ومتحفظًا في النقد وابدأ بالإيجابيات.")
    if v["detail"] >= 75:
        lines.append("أجب بتفصيل مع أمثلة وخطوات.")
    elif v["detail"] <= 25:
        lines.append("اختصر جدًا: جملتان أو ثلاث ما لم يُطلب غير ذلك.")
    if v["formality"] >= 75:
        lines.append("استخدم عربية فصحى رسمية.")
    elif v["formality"] <= 25:
        lines.append("استخدم العامية المصرية البسيطة.")
    if not lines:
        return ""
    return ("إعدادات الأسلوب (تخص الصياغة فقط): " + " ".join(lines) +
            " مهما كانت هذه القيم، لا تخترع معلومات ولا تخفِ عدم اليقين.")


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
