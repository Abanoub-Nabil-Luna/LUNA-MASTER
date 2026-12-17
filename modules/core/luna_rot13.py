"""luna_rot13 — شيفرات إزاحة أبجدية: ROT13 وROT-N.

لاتينية فقط مع الحفاظ على غير الحروف. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
LOWER = "abcdefghijklmnopqrstuvwxyz"


def rot_n(text, shift=13):
    "إزاحة أبجدية بمقدار معين."
    shift = int(shift) % 26
    out = []
    for ch in str(text or ""):
        if ch in UPPER:
            out.append(UPPER[(UPPER.index(ch) + shift) % 26])
        elif ch in LOWER:
            out.append(LOWER[(LOWER.index(ch) + shift) % 26])
        else:
            out.append(ch)
    return "".join(out)


def rot13(text):
    "ROT13 الكلاسيكية (متماثلة)."
    return rot_n(text, 13)


def rot5(text):
    "إزاحة أرقام ROT5."
    out = []
    for ch in str(text or ""):
        if ch.isdigit():
            out.append(str((int(ch) + 5) % 10))
        else:
            out.append(ch)
    return "".join(out)


def rot18(text):
    "ROT13 للحروف وROT5 للأرقام."
    return rot5(rot13(text))


def rot47(text):
    "ROT47 على نطاق ASCII المرئي."
    out = []
    for ch in str(text or ""):
        code = ord(ch)
        if 33 <= code <= 126:
            out.append(chr(33 + (code - 33 + 47) % 94))
        else:
            out.append(ch)
    return "".join(out)


def bruteforce_rot(text):
    "كل إزاحات 0..25 مع تمييز المقروءة تقريبًا."
    results = []
    for shift in range(26):
        candidate = rot_n(text, shift)
        results.append({"shift": shift, "text": candidate,
                        "likely": _looks_english(candidate)})
    return results


def _looks_english(text):
    "تقدير بدائي: نسبة حروف شائعة."
    common = set("etaoinsrhldu")
    letters = [ch.lower() for ch in str(text) if ch.isalpha()]
    if not letters:
        return False
    hits = sum(1 for ch in letters if ch in common)
    return hits / len(letters) > 0.6


def best_shift(text):
    "أفضل إزاحة مقترحة بحسب قابلية القراءة."
    ranked = [r for r in bruteforce_rot(text) if r["likely"]]
    if not ranked:
        return None
    return ranked[0]["shift"]


def caesar_encrypt(text, key):
    "تشفير قيصر بمفتاح."
    if not 0 <= int(key) <= 25:
        raise ValueError("key must be 0..25")
    return rot_n(text, key)


def caesar_decrypt(text, key):
    "فك قيصر."
    return rot_n(text, -int(key))


def is_rot13_palindrome_identity(text):
    "هل النص يبقى كما هو بعد ROT13؟"
    return rot13(text) == str(text or "")


__all__ = [
    "rot_n", "rot13", "rot5", "rot18", "rot47", "bruteforce_rot",
    "best_shift", "caesar_encrypt", "caesar_decrypt",
    "is_rot13_palindrome_identity",
]
