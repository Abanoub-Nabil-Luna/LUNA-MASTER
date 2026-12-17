"""luna_rle_encode — ترميز الطول التشغيلي RLE.

ضغط نصوص المتكررة وفكّها. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def encode(text):
    "يرمز نصًا: aaabb -> a3b2."
    text = str(text or "")
    if not text:
        return ""
    out = []
    current = text[0]
    count = 1
    for ch in text[1:]:
        if ch == current:
            count += 1
        else:
            out.append(current + (str(count) if count > 1 else ""))
            current = ch
            count = 1
    out.append(current + (str(count) if count > 1 else ""))
    return "".join(out)


def encode_pairs(text):
    "ترميز كأزواج (حرف، عدد)."
    text = str(text or "")
    pairs = []
    for ch in text:
        if pairs and pairs[-1][0] == ch:
            pairs[-1] = (ch, pairs[-1][1] + 1)
        else:
            pairs.append((ch, 1))
    return pairs


def decode(encoded):
    "يفك ترميز a3b2 -> aaabb."
    encoded = str(encoded or "")
    out = []
    index = 0
    while index < len(encoded):
        ch = encoded[index]
        index += 1
        digits = ""
        while index < len(encoded) and encoded[index].isdigit():
            digits += encoded[index]
            index += 1
        if digits:
            out.append(ch * int(digits))
        else:
            out.append(ch)
    return "".join(out)


def decode_pairs(pairs):
    "يفك أزواجًا."
    out = []
    for ch, count in pairs:
        count = int(count)
        if count < 1:
            raise ValueError("bad count")
        out.append(ch * count)
    return "".join(out)


def compression_ratio(text):
    "نسبة الضغط: طول المشفر / الأصلي."
    original = len(str(text or ""))
    if original == 0:
        return 1.0
    return round(len(encode(text)) / original, 4)


def is_lossless(text):
    "هل الترميز قابل للاسترجاع تمامًا؟"
    return decode(encode(text)) == str(text or "")


def runs(text):
    "قائمة التتابعات (الرمز، الطول)."
    return encode_pairs(text)


def longest_run(text):
    "أطول تتابع متكرر."
    pairs = encode_pairs(text)
    if not pairs:
        return ("", 0)
    return max(pairs, key=lambda pair: pair[1])


def encode_digits_only(text):
    "يرمز مع تجاهل الأرقام الأصلية (استبدالها)."
    text = str(text or "")
    cleaned = "".join(ch for ch in text if not ch.isdigit())
    return encode(cleaned)


def expand_to_fixed(encoded, width):
    "يوسع الترميز لعرض ثابت بقص أو حشو."
    decoded = decode(encoded)
    if len(decoded) >= width:
        return decoded[:width]
    return decoded + " " * (width - len(decoded))


__all__ = [
    "encode", "encode_pairs", "decode", "decode_pairs",
    "compression_ratio", "is_lossless", "runs", "longest_run",
    "encode_digits_only", "expand_to_fixed",
]
