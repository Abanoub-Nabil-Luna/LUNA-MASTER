"""luna_run_length — ترميز الأطوال.

ضغط RLE وفكّه لأنساق نصية وقوائم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def rle_encode(text):
        "ترميز أطوال التكرارات للنص."
        text = str(text)
        if not text:
                return ""
        out = []
        current = text[0]
        count = 1
        for char in text[1:]:
                if char == current:
                        count += 1
                else:
                        out.append(current + str(count))
                        current = char
                        count = 1
        out.append(current + str(count))
        return "".join(out)


def rle_decode(encoded):
        "فكّ ترميز الأطوال."
        encoded = str(encoded)
        out = []
        index = 0
        while index < len(encoded):
                char = encoded[index]
                index += 1
                digits = ""
                while index < len(encoded) and encoded[index].isdigit():
                        digits += encoded[index]
                        index += 1
                if not digits:
                        raise ValueError("bad rle input")
                out.append(char * int(digits))
        return "".join(out)


def rle_pairs(values):
        "أزواج (القيمة، العدد) لأي قائمة."
        pairs = []
        for value in values:
                if pairs and pairs[-1][0] == value:
                        pairs[-1][1] += 1
                else:
                        pairs.append([value, 1])
        return [tuple(pair) for pair in pairs]


def rle_pairs_expand(pairs):
        "توسيع أزواج RLE إلى القائمة الأصلية."
        out = []
        for value, count in pairs:
                count = int(count)
                if count < 0:
                        raise ValueError("count must be non-negative")
                out.extend([value] * count)
        return out


def compression_ratio(text):
        "نسبة الضغط len(encoded)/len(original)."
        text = str(text)
        if not text:
                return 0.0
        encoded = rle_encode(text)
        return round(len(encoded) / len(text), 4)


__all__ = [
        "rle_encode", "rle_decode", "rle_pairs",
        "rle_pairs_expand", "compression_ratio",
]
