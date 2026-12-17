# -*- coding: utf-8 -*-
"""وحدة VEIO — الصورة القياسية للاختصارات (veio_hotkey_canonical_form).

توحّد كتابة اختصارات لوحة المفاتيح إلى صورة قياسية واحدة: معدِّلات
بالترتيب الثابت Ctrl ثم Alt ثم Shift ثم Meta، ثم مفتاح واحد في
النهاية — بحيث يقارن الاختصاران نصيًا بأمان.

العقد:
- الفاصل "+" ولا يسمح بعنصر فارغ حوله؛ والحد الأقصى خمسة عناصر.
- معدِّل واحد على الأقل غير إلزامي، لكن مفتاحًا ختاميًا واحدًا
  غير معدِّل إلزامي؛ وتكرار المعدِّل يُدمج بلا خطأ.
- مفتاح غير معروف محرف واحد يقبل ويكبّر حروفه؛ والمفاتيح المعروفة
  تُطابق من جدول الأسماء.
- أي إدخال غير صحيح يرفع HotkeyError برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Dict, List

__all__ = ["HotkeyError", "MODIFIER_ORDER", "KEY_NAME_MAP", "canonical_hotkey", "is_canonical_hotkey", "parse_hotkey"]


class HotkeyError(ValueError):
    """خطأ صيغة الاختصارات — الرسائل عربية للمستخدم."""


MODIFIER_ORDER = ("Ctrl", "Alt", "Shift", "Meta")

KEY_NAME_MAP: Dict[str, str] = {
    "esc": "Esc", "escape": "Esc", "enter": "Enter", "return": "Enter",
    "tab": "Tab", "space": "Space", "up": "Up", "down": "Down",
    "left": "Left", "right": "Right", "del": "Del", "delete": "Del",
    "ins": "Ins", "insert": "Ins", "home": "Home", "end": "End",
    "pgup": "PgUp", "pgdn": "PgDn",
}

_MODIFIER_ALIASES: Dict[str, str] = {
    "ctrl": "Ctrl", "control": "Ctrl",
    "alt": "Alt",
    "shift": "Shift",
    "meta": "Meta", "win": "Meta", "cmd": "Meta",
}


def _require_text(text) -> None:
    """يرفض أي نوع غير نصي برسالة عربية تحدد النوع الواصل."""
    if not isinstance(text, str):
        raise HotkeyError("الاختصار يجب أن يكون نصًا، ووصل: " + type(text).__name__)


def _canonical_token(token: str) -> str:
    """يحوّل عنصرًا واحدًا إلى صورته القياسية أو يرفضه."""
    lowered = token.lower()
    if lowered in _MODIFIER_ALIASES:
        return _MODIFIER_ALIASES[lowered]
    if lowered in KEY_NAME_MAP:
        return KEY_NAME_MAP[lowered]
    if len(lowered) == 2 and lowered[0] == "f" and lowered[1].isdigit():
        return "F" + lowered[1]
    if len(token) == 1:
        return token.upper()
    raise HotkeyError("مفتاح غير معروف في الاختصار: " + token)


def parse_hotkey(text: str) -> List[str]:
    """يفكك نص الاختصار إلى عناصر قياسية بترتيب ثابت.

    العقد: المعدِّلات أولًا بترتيب MODIFIER_ORDER ثم المفتاح الختامي
    وحده؛ والتكرارات تُدمج؛ والمكرر المختلف مرفوض.
    """
    _require_text(text)
    parts = [part.strip() for part in text.split("+")]
    if any(part == "" for part in parts):
        raise HotkeyError("عنصر فارغ حول الفاصل + في: " + text)
    if len(parts) > 5:
        raise HotkeyError("عدد عناصر الاختصار يتجاوز الحد خمسة")
    seen_modifiers: List[str] = []
    key = ""
    for part in parts:
        canonical = _canonical_token(part)
        if canonical in MODIFIER_ORDER:
            if canonical not in seen_modifiers:
                seen_modifiers.append(canonical)
        else:
            if key:
                raise HotkeyError("مفتاحان ختاميان في اختصار واحد: " + text)
            key = canonical
    if not key:
        raise HotkeyError("لا يوجد مفتاح ختامي في: " + text)
    ordered = [m for m in MODIFIER_ORDER if m in seen_modifiers]
    return ordered + [key]


def canonical_hotkey(text: str) -> str:
    """يعيد الصورة القياسية للاختصار.

    أمثلة:
    - "shift+ctrl+p" تصير "Ctrl+Shift+P".
    - "f5" تبقى "F5".

    العقد: is_canonical_hotkey(canonical_hotkey(x)) تساوي True دائمًا.
    """
    _require_text(text)
    return "+".join(parse_hotkey(text))


def is_canonical_hotkey(text: str) -> bool:
    """يفحص أن النص في الصورة القياسية أصلًا.

    العقد: النتيجة True تعني أن canonical_hotkey يعيد النص نفسه.
    """
    _require_text(text)
    try:
        return canonical_hotkey(text) == text
    except HotkeyError:
        return False
