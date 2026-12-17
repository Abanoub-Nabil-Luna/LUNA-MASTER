"""Run-length encoding codec with exact roundtrip guarantees (pure).

Encodes repetitive strings compactly and decodes them back exactly:
ترميز حتمي (زوج حرف:عدد بفواصل)، فك صارم يرفض أي بنية مشوهة برمز واضح،
ودورة كاملة مضمونة الصحة. بلا اعتماديات — مفيد لضغط حالات التكرار.
"""
from __future__ import annotations

from dataclasses import dataclass

_MAX_INPUT = 100_000
_MAX_DECODED = 100_000
_PAIR_SEPARATOR = ";"
_COUNT_SEPARATOR = ":"


class RleError(ValueError):
    """خطأ ترميز أو فك RLE: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class RlePair:
    """زوج ترميز: محرف وعدد تكرار >= 1."""

    char: str
    count: int

    def __post_init__(self) -> None:
        if not isinstance(self.char, str) or len(self.char) != 1:
            raise RleError("char_invalid", "المحرف محرف واحد بالضبط")
        if self.char in (_PAIR_SEPARATOR, _COUNT_SEPARATOR):
            raise RleError("reserved_char", "محرف محجوز للترميز: " + self.char)
        if not isinstance(self.count, int) or isinstance(self.count, bool) or self.count < 1 or self.count > _MAX_DECODED:
            raise RleError("count_invalid", "العدد عدد صحيح بين 1 و السقف")


def encode(text: str) -> str:
    """يرمز نصًا إلى أزواج حرف:عدد حتمية."""
    if not isinstance(text, str):
        raise RleError("text_invalid", "النص يجب أن يكون نصًا")
    if len(text) > _MAX_INPUT:
        raise RleError("text_too_long", "النص أطول من السقف: " + str(_MAX_INPUT))
    if not text:
        return ""
    pairs: list[str] = []
    current = text[0]
    count = 0
    for char in text:
        if char in (_PAIR_SEPARATOR, _COUNT_SEPARATOR):
            raise RleError("reserved_char", "محرف محجوز داخل النص: " + char)
        if char == current:
            count += 1
        else:
            pairs.append(current + _COUNT_SEPARATOR + str(count))
            current = char
            count = 1
    pairs.append(current + _COUNT_SEPARATOR + str(count))
    return _PAIR_SEPARATOR.join(pairs)


def decode(encoded: str) -> str:
    """يفك ترميز RLE بدقة؛ أي بنية مشوهة ترفع خطأ برمز واضح."""
    if not isinstance(encoded, str):
        raise RleError("encoded_invalid", "المُرمَّز يجب أن يكون نصًا")
    if not encoded:
        return ""
    parts = encoded.split(_PAIR_SEPARATOR)
    rebuilt: list[str] = []
    total = 0
    for part in parts:
        pieces = part.split(_COUNT_SEPARATOR)
        if len(pieces) != 2:
            raise RleError("pair_malformed", "زوج مشوه: " + part)
        char, raw_count = pieces
        if len(char) != 1:
            raise RleError("char_invalid", "المحرف محرف واحد: " + char)
        if not raw_count.isdigit() or raw_count.startswith("0"):
            raise RleError("count_malformed", "عدد غير صالح: " + raw_count)
        count = int(raw_count)
        if count < 1 or count > _MAX_DECODED:
            raise RleError("count_out_of_range", "العدد خارج النطاق: " + raw_count)
        if char in (_PAIR_SEPARATOR, _COUNT_SEPARATOR):
            raise RleError("reserved_char", "محرف محجوز داخل المُرمَّز")
        total += count
        if total > _MAX_DECODED:
            raise RleError("decoded_too_long", "الفك يتجاوز السقف: " + str(_MAX_DECODED))
        rebuilt.append(char * count)
    return "".join(rebuilt)


def roundtrip_ok(text: str) -> bool:
    """فحص مضمونة الدورة: encode ثم decode يعيدان النص نفسه."""
    return decode(encode(text)) == text


def compression_ratio(text: str) -> tuple[int, int]:
    """نسبة الضغط كسر مختزل: طول المُرمَّز على طول الأصل."""
    encoded = encode(text)
    if not text:
        return (0, 1)
    import math
    common = math.gcd(len(encoded), len(text)) or 1
    return (len(encoded) // common, len(text) // common)


__all__ = ["RleError", "RlePair", "encode", "decode", "roundtrip_ok", "compression_ratio"]
