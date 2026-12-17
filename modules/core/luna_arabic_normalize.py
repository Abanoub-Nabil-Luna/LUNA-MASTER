"""luna_arabic_normalize — تطبيع النص العربي للفهرسة والمقارنة.

إزالة التشكيل، توحيد الهمزات، الألف، الياء، التاء المربوطة، والتطويل.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re

_DIACRITICS = _re.compile(r"[\u064B-\u0652\u0670\u06D6-\u06ED]")
_TATWEEL = _re.compile("\u0640+")


def strip_diacritics(text):
    "يزيل الحركات والتشكيل والقرآنات الصغيرة."
    return _DIACRITICS.sub("", str(text or ""))


def strip_tatweel(text):
    "يزيل محرف التطويل (كشيدة)."
    return _TATWEEL.sub("", str(text or ""))


def normalize_alef(text):
    "يوحد الألف بأنواعها (أ إ آ ٱ) إلى ألف مجردة."
    data = str(text or "")
    for ch in ("\u0623", "\u0625", "\u0622", "\u0671"):
        data = data.replace(ch, "\u0627")
    return data


def normalize_ya(text):
    "يوحد الياء والألف المقصورة (ي ى) إلى ياء."
    return str(text or "").replace("\u0649", "\u064a")


def normalize_ta_marbuta(text):
    "يحول التاء المربوطة إلى هاء (للمقارنة فقط)."
    return str(text or "").replace("\u0629", "\u0647")


def normalize_hamza(text):
    "يوحد الهمزات المنفصلة والمتصلة على ألف."
    data = str(text or "")
    data = data.replace("\u0624", "\u0648")
    data = data.replace("\u0626", "\u064a")
    return normalize_alef(data)


def light_normalize(text):
    "تطبيع خفيف: تشكيل + تطويل + ألف + ياء (بدون تاء مربوطة)."
    data = strip_diacritics(text)
    data = strip_tatweel(data)
    data = normalize_alef(data)
    return normalize_ya(data)


def full_normalize(text):
    "تطبيع كامل يشمل التاء المربوطة والهمزات — للمقارنة الصارمة."
    data = light_normalize(text)
    data = normalize_hamza(data)
    return normalize_ta_marbuta(data)


def collapse_spaces(text):
    "يطوي المسافات المتتالية ويقص الطرفين."
    return " ".join(str(text or "").split())


def is_arabic(text, threshold=0.3):
    "هل النص عربي غالبًا بنسبة محارف عربية؟"
    data = str(text or "")
    if not data:
        return False
    arabic = sum(1 for ch in data if "\u0600" <= ch <= "\u06FF")
    letters = sum(1 for ch in data if ch.isalpha())
    if letters == 0:
        return False
    return arabic / letters >= threshold


def arabic_ratio(text):
    "نسبة المحارف العربية من الحروف."
    data = str(text or "")
    letters = sum(1 for ch in data if ch.isalpha())
    if letters == 0:
        return 0.0
    arabic = sum(1 for ch in data if "\u0600" <= ch <= "\u06FF")
    return arabic / letters


def token_eq(a, b, strict=False):
    "مقارنة كلمتين بعد التطبيع (كامل افتراضيًا)."
    if strict:
        return light_normalize(a) == light_normalize(b)
    return full_normalize(a) == full_normalize(b)


def dedupe_variants(words):
    "يحذف المتكررات بعد التطبيع الكامل مع حفظ الترتيب."
    seen = set()
    out = []
    for word in words:
        key = full_normalize(word)
        if key not in seen:
            seen.add(key)
            out.append(word)
    return out


__all__ = [
    "strip_diacritics", "strip_tatweel", "normalize_alef", "normalize_ya",
    "normalize_ta_marbuta", "normalize_hamza", "light_normalize",
    "full_normalize", "collapse_spaces", "is_arabic", "arabic_ratio",
    "token_eq", "dedupe_variants",
]
