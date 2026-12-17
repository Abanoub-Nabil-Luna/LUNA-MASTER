"""luna_phone_normalize — تطبيع وتحقق أرقام الهاتف المصرية/الدولية.

E.164 مبسّط وفصل رمز الدولة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

COUNTRY_CODES = {
    "20": "EG", "966": "SA", "971": "AE", "962": "JO",
    "1": "US", "44": "GB", "49": "DE", "33": "FR",
}

AR_EG_PREFIXES = ("10", "11", "12", "15")


def strip_noise(text):
    "يزيل كل ما عدا الأرقام وعلامة + البادئة."
    text = str(text or "").strip()
    out = []
    for index, ch in enumerate(text):
        if ch.isdigit():
            out.append(ch)
        elif ch == "+" and index == 0:
            out.append("+")
    return "".join(out)


def normalize(text, default_country="20"):
    "يطبّع الرقم إلى صيغة دولية بدون + أو معها حسب المدخل."
    cleaned = strip_noise(text)
    if not cleaned:
        raise ValueError("empty phone number")
    if cleaned.startswith("+"):
        return cleaned
    digits = cleaned.lstrip("0")
    if digits.startswith(default_country) and len(digits) > 10:
        return "+" + digits
    return "+" + default_country + digits


def split_country(text):
    "يفصل رمز الدولة عن الباقي إن أمكن."
    cleaned = strip_noise(text)
    if cleaned.startswith("+"):
        cleaned = cleaned[1:]
    for code in sorted(COUNTRY_CODES, key=len, reverse=True):
        if cleaned.startswith(code):
            return code, COUNTRY_CODES[code], cleaned[len(code):]
    return None, None, cleaned


def to_local_egypt(text):
    "يرجع الصيغة المحلية المصرية 01XXXXXXXXX."
    code, _, national = split_country(text)
    national = national.lstrip("0")
    if code != "20":
        raise ValueError("not an Egyptian number: " + str(text))
    if not national.startswith("1") or len(national) != 10:
        raise ValueError("not a mobile number: " + national)
    return "0" + national


def is_egypt_mobile(text):
    "هل رقما مصرّي محمول صالح؟"
    try:
        local = to_local_egypt(text)
    except ValueError:
        return False
    return local[1:3] in AR_EG_PREFIXES


def operator_of(text):
    "اسم المشغل المصري تقديريًا."
    try:
        local = to_local_egypt(text)
    except ValueError:
        return None
    prefix = local[1:3]
    if prefix == "10":
        return "vodafone"
    if prefix == "11":
        return "etisalat"
    if prefix == "12":
        return "orange"
    if prefix == "15":
        return "we"
    return None


def mask(text, visible=3):
        "يخفي معظم الرقم: 01xxxxx789."
    local = strip_noise(text)
    if len(local) <= visible:
        return "*" * len(local)
    return "*" * (len(local) - visible) + local[-visible:]


def format_grouped(text):
    "يجمع الأرقام في مجموعات منفصلة بشرطات."
    cleaned = strip_noise(text).lstrip("+")
    if len(cleaned) < 7:
        raise ValueError("too short to group")
    return "-".join(cleaned[i:i + 3] for i in range(0, len(cleaned) - 1, 3))


__all__ = [
    "COUNTRY_CODES", "AR_EG_PREFIXES", "strip_noise", "normalize",
    "split_country", "to_local_egypt", "is_egypt_mobile", "operator_of",
    "mask", "format_grouped",
]
