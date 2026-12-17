"""luna_soundex — خوارزمية Soundex اللاتينية مع نسخة عربية مبسطة.

ترميز صوتي للمقارنة بين الأسماء. مكتبة قياسية فقط، بلا اعتماديات.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

_CODES = {
    "B": "1", "F": "1", "P": "1", "V": "1",
    "C": "2", "G": "2", "J": "2", "K": "2", "Q": "2", "S": "2", "X": "2", "Z": "2",
    "D": "3", "T": "3",
    "L": "4",
    "M": "5", "N": "5",
    "R": "6",
}
_VOWELS = set("AEIOUYHW")
_AR_CODES = {
    "\u0628": "1", "\u0641": "1",
    "\u062c": "2", "\u0632": "2", "\u0633": "2", "\u0634": "2", "\u0635": "2", "\u0636": "2", "\u062b": "2", "\u0630": "2",
    "\u062f": "3", "\u062a": "3", "\u0637": "3", "\u0638": "3",
    "\u0644": "4",
    "\u0645": "5", "\u0646": "5",
    "\u0631": "6",
}


def soundex(text, length=4):
    "ترميز Soundex قياسي (حرف + 3 أرقام افتراضيًا)."
    data = str(text or "").strip().upper()
    if not data:
        return ""
    first = data[0]
    if not first.isalpha():
        return ""
    codes = []
    prev_code = _CODES.get(first, "")
    for ch in data[1:]:
        if not ch.isalpha():
            continue
        code = _CODES.get(ch, "")
        if ch in _VOWELS:
            prev_code = ""
            continue
        if code and code != prev_code:
            codes.append(code)
        prev_code = code
    result = first + "".join(codes)
    result = (result + "000")[:max(1, int(length))]
    return result


def sounds_like(a, b, length=4):
    "هل ترميزان متساويان؟"
    return soundex(a, length) == soundex(b, length) != ""


def arabic_soundex(text, length=5):
    "نسخة عربية مبسطة: أول حرف + رموز متمايزة."
    data = str(text or "").strip()
    if not data:
        return ""
    first = data[0]
    codes = []
    prev = _AR_CODES.get(first, "")
    for ch in data[1:]:
        code = _AR_CODES.get(ch, "")
        if code and code != prev:
            codes.append(code)
        if ch not in _AR_CODES:
            prev = ""
            continue
        prev = code
    result = first + "".join(codes)
    return result[:max(1, int(length))]


def arabic_sounds_like(a, b, length=5):
    "مقارنة ترميزين عربيين."
    return arabic_soundex(a, length) == arabic_soundex(b, length) != ""


def group_by_soundex(names, length=4):
    "يجمع أسماء حسب الترميز الصوتي."
    groups = {}
    for name in names:
        key = soundex(name, length)
        if key:
            groups.setdefault(key, []).append(name)
    return groups


def phonetic_candidates(query, names, length=4):
    "كل الأسماء ذات الترميز نفسه."
    key = soundex(query, length)
    if not key:
        return []
    return [n for n in names if soundex(n, length) == key]


__all__ = [
    "soundex", "sounds_like", "arabic_soundex", "arabic_sounds_like",
    "group_by_soundex", "phonetic_candidates",
]
