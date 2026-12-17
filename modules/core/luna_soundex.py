"""luna_soundex — خوارزمية سونيكس الصوتية.

تجميع أسماء بحسب النطق الإنجليزي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

CODES = {
    "b": "1", "f": "1", "p": "1", "v": "1",
    "c": "2", "g": "2", "j": "2", "k": "2", "q": "2",
    "s": "2", "x": "2", "z": "2",
    "d": "3", "t": "3",
    "l": "4",
    "m": "5", "n": "5",
    "r": "6",
}


def soundex(name):
    "كود سونيكس لاسم إنجليزي."
    text = "".join(ch for ch in str(name).lower() if ch.isalpha())
    if not text:
        return "0000"
    first = text[0].upper()
    digits = []
    previous_code = CODES.get(text[0], "")
    for char in text[1:]:
        code = CODES.get(char, "")
        if code and code != previous_code:
            digits.append(code)
        if char not in "hw":
            previous_code = code
    digits = "".join(digits)[:3]
    return (first + digits + "000")[:4]


def soundex_equal(a, b):
    "هل الكودان متطابقان؟"
    return soundex(a) == soundex(b)


def soundex_distance(a, b):
    "عدد خانات سونيكس المختلفة."
    code_a = soundex(a)
    code_b = soundex(b)
    return sum(1 for x, y in zip(code_a, code_b) if x != y)


def group_by_soundex(names):
    "يجمع الأسماء حسب الكود."
    groups = {}
    for name in names:
        code = soundex(name)
        groups.setdefault(code, []).append(name)
    return groups


def soundex_map(names):
    "خريطة اسم إلى كود."
    return {name: soundex(name) for name in names}


__all__ = ["soundex", "soundex_equal", "soundex_distance", "group_by_soundex", "soundex_map"]
