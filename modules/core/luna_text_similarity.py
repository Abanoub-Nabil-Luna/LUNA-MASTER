"""Arabic-aware text normalization and near-duplicate detection (pure).

Utilities for comparing short Arabic/English texts the way LUNA sees them:
normalize first (تشكيل، تطويل، همزات، تاء مربوطة، ألف مقصورة، مسافات)،
then compare token sets with Jaccard similarity. بلا شبكة ولا نماذج ثقيلة —
مقارنة معجمية حتمية صرفة تصلح لفلترة الملاحظات والتقارير المكررة.

Design:
- normalize_text: تطبيع صرفي عربي صريح قابل للاختبار حرفًا بحرف؛
- tokens(text): رموز مطبعة بطول أدنى؛
- similarity(a, b): Jaccard على الرموز — 1.0 للتطابق التام و0.0 للتفاهم
  التام، وبدون رموز مشتركة مع نصين فارغين تعيد 0.0 لا قيمة خادعة؛
- find_duplicates(items, threshold): يكتشف الأزواج القريبة ضمن مجموعة
  محدودة بالسقف، بأزواج مرتبة حتميًا؛
- render_duplicates: تقرير عربي حتمي.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# حدود صارمة.
_MAX_TEXT = 10_000
_MAX_ITEMS = 500
_MIN_TOKEN = 2

# تطبيع الحروف العربية: التشكيل والتطويل يحذفان، والهمزات والألفات توحّد.
_DIACRITICS = re.compile(r"[\u064B-\u065F\u0670]")
_TATWEEL = "\u0640"
_WHITESPACE = re.compile(r"\s+")
_TOKEN_SPLIT = re.compile(r"[^\w\u0600-\u06FF]+", re.UNICODE)

_CHAR_MAP = {
    "\u0622": "\u0627",  # آ -> ا
    "\u0623": "\u0627",  # أ -> ا
    "\u0625": "\u0627",  # إ -> ا
    "\u0649": "\u064A",  # ى -> ي
    "\u0629": "\u0647",  # ة -> ه
}


class TextSimilarityError(ValueError):
    """خطأ استخدام مقارنة النصوص: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def normalize_text(text: str) -> str:
    """يطبّع نصًا عربيًا/لاتينيًا: حروف، تشكيل، تطويل، ومسافات."""
    if not isinstance(text, str):
        raise TextSimilarityError("text_invalid", "النص يجب أن يكون نصًا")
    if len(text) > _MAX_TEXT:
        raise TextSimilarityError("text_too_long", "النص أطول من السقف: " + str(_MAX_TEXT))
    dropped = text.replace(_TATWEEL, "")
    dropped = _DIACRITICS.sub("", dropped)
    mapped = "".join(_CHAR_MAP.get(char, char) for char in dropped)
    collapsed = _WHITESPACE.sub(" ", mapped)
    return collapsed.strip()


def tokens(text: str) -> frozenset[str]:
    """رموز النص المطبعة بطول لا يقل عن الحد الأدنى."""
    normalized = normalize_text(text)
    raw = [chunk for chunk in _TOKEN_SPLIT.split(normalized) if chunk]
    return frozenset(chunk.casefold() for chunk in raw if len(chunk) >= _MIN_TOKEN)


def similarity(first: str, second: str) -> float:
    """تشابه Jaccard بين رموز نصين؛ نصان بلا رموز يعتبران غير متشابهين."""
    first_tokens = tokens(first)
    second_tokens = tokens(second)
    if not first_tokens or not second_tokens:
        return 0.0
    union = first_tokens | second_tokens
    if not union:
        return 0.0
    return len(first_tokens & second_tokens) / len(union)


@dataclass(frozen=True)
class DuplicatePair:
    """زوج قريب التكرار: معرفا النصين ودرجة تشابههما."""

    first_id: str
    second_id: str
    score: float


def find_duplicates(items: list[tuple[str, str]], threshold: float = 0.8) -> tuple[DuplicatePair, ...]:
    """يكتشف أزواج التكرار القريب ضمن مجموعة نصوص معرفة بمعرفات.

    items: قائمة (id, نص). الأزواج مرتبة حتميًا (بالدرجة تنازليًا ثم
    بالمعرفين). أي معرف مكرر في المدخل يرفع خطأً — الفهرسة بالمعرف شرط.
    """
    if not isinstance(items, list):
        raise TextSimilarityError("items_invalid", "المدخل يجب أن يكون قائمة أزواج")
    if len(items) > _MAX_ITEMS:
        raise TextSimilarityError("too_many_items", "عدد النصوص يتجاوز السقف: " + str(_MAX_ITEMS))
    if not isinstance(threshold, (int, float)) or isinstance(threshold, bool) or not (0.0 < threshold <= 1.0):
        raise TextSimilarityError("threshold_invalid", "العتبة يجب أن تكون بين 0 و 1")
    seen_ids: set[str] = set()
    prepared: list[tuple[str, frozenset[str]]] = []
    for item_id, text in items:
        if not isinstance(item_id, str) or not item_id:
            raise TextSimilarityError("item_id_invalid", "معرف النص يجب أن يكون نصًا غير فارغ")
        if item_id in seen_ids:
            raise TextSimilarityError("item_id_duplicate", "معرف مكرر في المدخل: " + item_id)
        seen_ids.add(item_id)
        prepared.append((item_id, tokens(text)))
    pairs: list[DuplicatePair] = []
    for i in range(len(prepared)):
        for j in range(i + 1, len(prepared)):
            left_id, left_tokens = prepared[i]
            right_id, right_tokens = prepared[j]
            union = left_tokens | right_tokens
            score = 0.0
            if left_tokens and right_tokens and union:
                score = len(left_tokens & right_tokens) / len(union)
            if score >= threshold:
                pairs.append(DuplicatePair(first_id=left_id, second_id=right_id, score=round(score, 4)))
    pairs.sort(key=lambda pair: (-pair.score, pair.first_id, pair.second_id))
    return tuple(pairs)


def render_duplicates(pairs: tuple[DuplicatePair, ...]) -> str:
    """يرندر أزواج التكرار عربيًا بشكل حتمي."""
    if not isinstance(pairs, tuple):
        raise TextSimilarityError("pairs_invalid", "المُرندَر يجب أن يكون مجموعة أزواج")
    lines = ["التكرار القريب — أزواج: " + str(len(pairs))]
    for pair in pairs:
        score_text = "{:.2f}".format(pair.score)
        lines.append("- " + pair.first_id + " ≈ " + pair.second_id + " (" + score_text + ")")
    return "\n".join(lines)


__all__ = [
    "TextSimilarityError",
    "DuplicatePair",
    "normalize_text",
    "tokens",
    "similarity",
    "find_duplicates",
    "render_duplicates",
]
