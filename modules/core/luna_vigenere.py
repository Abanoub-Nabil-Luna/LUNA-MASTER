"""luna_vigenere — شيفرة فيجينير مع مفتاح نصي وكسر بطول مفتاح معروف.

لاتيني فقط؛ تعليمية. مكتبة قياسية فقط، بلا اعتماديات.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

_UP = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def _key_stream(key, length):
    key_letters = [ch for ch in str(key or "").upper() if ch in _UP]
    if not key_letters:
        raise ValueError("key must contain latin letters")
    stream = []
    for i in range(length):
        stream.append(_UP.index(key_letters[i % len(key_letters)]))
    return stream


def _transform(text, key, sign):
    stream = _key_stream(key, sum(1 for ch in str(text or "") if ch in _UP or ch.lower() in _UP.lower()))
    out = []
    idx = 0
    for ch in str(text or ""):
        upper = ch in _UP
        lower = ch.islower() and ch.upper() in _UP
        if upper or lower:
            base = _UP if upper else _UP.lower()
            pos = base.index(ch.upper() if upper else ch)
            shift = sign * stream[idx]
            idx += 1
            new_ch = base[(pos + shift) % 26]
            out.append(new_ch)
        else:
            out.append(ch)
    return "".join(out)


def encrypt(text, key):
    "يشفر بمفتاح فيجينير."
    return _transform(text, key, 1)


def decrypt(text, key):
    "يفك بمفتاح."
    return _transform(text, key, -1)


def encrypt_with_numeric_key(text, numbers):
    "مفتاح رقمي مباشر (قائمة إزاحات)."
    if not numbers:
        raise ValueError("empty key numbers")
    out = []
    idx = 0
    for ch in str(text or ""):
        if ch.upper() in _UP and ch.isalpha():
            base = _UP if ch.isupper() else _UP.lower()
            pos = base.index(ch.upper() if ch.isupper() else ch)
            out.append(base[(pos + numbers[idx % len(numbers)]) % 26])
            idx += 1
        else:
            out.append(ch)
    return "".join(out)


def key_to_numbers(key):
    "يحول مفتاحًا نصيًا إلى أرقام."
    return _key_stream(key, len([c for c in str(key or "").upper() if c in _UP]))


def coincidence_index(text):
    "مؤشر التطابق لتقدير طول مفتاح."
    letters = [ch for ch in str(text or "").upper() if ch in _UP]
    n = len(letters)
    if n < 2:
        return 0.0
    counts = {}
    for ch in letters:
        counts[ch] = counts.get(ch, 0) + 1
    total = sum(c * (c - 1) for c in counts.values())
    return total / (n * (n - 1))


def average_column_ic(text, key_length):
    "متوسط مؤشر التطابق لأعمدة طول مفتاح مفترض."
    letters = [ch for ch in str(text or "").upper() if ch in _UP]
    if key_length < 1 or len(letters) < key_length * 2:
        return 0.0
    columns = [letters[i::key_length] for i in range(key_length)]
    values = [coincidence_index("".join(col)) for col in columns if len(col) > 1]
    if not values:
        return 0.0
    return sum(values) / len(values)


def guess_key_length(text, max_length=12):
    "يخمّن طول المفتاح بأفضل مؤشر تطابق أعمدة."
    best = 1
    best_ic = -1.0
    for k in range(2, max_length + 1):
        ic = average_column_ic(text, k)
        if ic > best_ic:
            best_ic = ic
            best = k
    return best, best_ic


__all__ = [
    "encrypt", "decrypt", "encrypt_with_numeric_key", "key_to_numbers",
    "coincidence_index", "average_column_ic", "guess_key_length",
]
