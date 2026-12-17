"""luna_caesar_cipher — شيفرة قيصر مع كسر تلقائي بالتحليل التكراري.

لاتيني فقط مع دعم أرقام اختيارية. تعليمي؛ ليس تشفيرًا حقيقيًا.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

_UP = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
_LOW = _UP.lower()
_ENGLISH_FREQ = {
    "E": 12.7, "T": 9.1, "A": 8.2, "O": 7.5, "I": 7.0, "N": 6.7,
    "S": 6.3, "H": 6.1, "R": 6.0, "D": 4.3, "L": 4.0, "C": 2.8,
    "U": 2.8, "M": 2.4, "W": 2.4, "F": 2.2, "G": 2.0, "Y": 2.0,
    "P": 1.9, "B": 1.5, "V": 1.0, "K": 0.8, "J": 0.15, "X": 0.15,
    "Q": 0.1, "Z": 0.07,
}


def _shift_char(ch, shift):
    if ch in _UP:
        return _UP[(_UP.index(ch) + shift) % 26]
    if ch in _LOW:
        return _LOW[(_LOW.index(ch) + shift) % 26]
    return ch


def encrypt(text, shift=3, include_digits=False):
    "يشفر بإزاحة معينة."
    shift = int(shift) % 26
    out = []
    for ch in str(text or ""):
        if include_digits and ch.isdigit():
            out.append(str((int(ch) + shift) % 10))
        else:
            out.append(_shift_char(ch, shift))
    return "".join(out)


def decrypt(text, shift=3, include_digits=False):
    "يفك شيفرة بإزاحة معاكسة."
    return encrypt(text, -int(shift), include_digits)


def rot13(text):
    "ROT13 الخاص (إزاحة 13)."
    return encrypt(text, 13)


def chi_squared_score(text):
    "درجة مطابقة توزيع حروف النص للإنجليزية (أقل = أفضل)."
    letters = [ch for ch in str(text or "").upper() if ch in _UP]
    if not letters:
        return float("inf")
    counts = {}
    for ch in letters:
        counts[ch] = counts.get(ch, 0) + 1
    total = len(letters)
    score = 0.0
    for ch in _UP:
        expected = _ENGLISH_FREQ[ch] / 100.0 * total
        observed = counts.get(ch, 0)
        score += (observed - expected) ** 2 / expected
    return score


def crack(text):
    "يخمّن أفضل إزاحة بتحليل التكرار؛ يرجع (الإزاحة، النص المفكوك)."
    best_shift = 0
    best_score = float("inf")
    best_plain = str(text or "")
    for shift in range(26):
        candidate = decrypt(text, shift)
        score = chi_squared_score(candidate)
        if score < best_score:
            best_score = score
            best_shift = shift
            best_plain = candidate
    return best_shift, best_plain


def shift_range(text, start=0, end=25):
    "كل الإزاحات من نطاق."
    return [(s, encrypt(text, s)) for s in range(int(start), int(end) + 1)]


def frequency_map(text):
    "تكرار الحروف كنسبة مئوية."
    letters = [ch for ch in str(text or "").upper() if ch in _UP]
    if not letters:
        return {}
    counts = {}
    for ch in letters:
        counts[ch] = counts.get(ch, 0) + 1
    total = len(letters)
    return {ch: c * 100.0 / total for ch, c in sorted(counts.items())}


__all__ = [
    "encrypt", "decrypt", "rot13", "chi_squared_score", "crack",
    "shift_range", "frequency_map",
]
