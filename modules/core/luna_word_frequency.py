"""Arabic word-frequency analyzer with deterministic top-k (pure).

Counts words the way LUNA's Arabic reports need: تطبيع عربي (تشكيل، همزات،
تاء مربوطة، تطويل) ثم عدّ دقيق، وكلمات توقف قابلة للتمرير، وقائمة أعلى-كي
حتمية حتى في التعادل (الترتيب: التكرار تنازليًا ثم الكلمة أبجديًا). بلا
نماذج ولا شبكة — عدّ معجمي صرف قابل للفحص.

Design:
- normalize_word: تطبيع صرفي لكل كلمة على حدة؛
- analyze(texts, stopwords, top): عدّ مجمّع عبر نصوص متعددة، سقف كلمات
  فريدة، وسقف طول نص؛
- التعادل حتمي: (التكرار، الكلمة) — نفس المدخل يعيد نفس النتيجة دائمًا؛
- coverage: حصة أعلى-كي من إجمالي الكلمات كسر مختزل؛
- render_top: عرض عربي حتمي.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

# حدود صارمة.
_MAX_TEXT = 100_000
_MAX_TEXTS = 50
_MAX_UNIQUE = 20_000
_MAX_TOP = 100
_MIN_WORD = 2
_TOKEN_RE = re.compile(r"[\u0600-\u06FFa-z0-9]+", re.UNICODE)
_DIACRITICS = re.compile(r"[\u064B-\u065F\u0670]")

_CHAR_MAP = {
    "\u0622": "\u0627", "\u0623": "\u0627", "\u0625": "\u0627",
    "\u0649": "\u064A", "\u0629": "\u0647", "\u0640": "",
}


class FrequencyError(ValueError):
    """خطأ تحليل التكرار: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def normalize_word(word: str) -> str:
    """يطبّع كلمة عربية: تشكيل، تطويل، همزات، تاء مربوطة، ألف مقصورة."""
    if not isinstance(word, str):
        raise FrequencyError("word_invalid", "الكلمة يجب أن تكون نصًا")
    lowered = word.casefold()
    without = _DIACRITICS.sub("", lowered)
    return "".join(_CHAR_MAP.get(char, char) for char in without)


@dataclass(frozen=True)
class WordCount:
    """كلمة بعدّها: التطبيع والتكرار."""

    word: str
    count: int


@dataclass(frozen=True)
class FrequencyReport:
    """تقرير تكرار: أعلى-كي + إجماليات دقيقة."""

    top: tuple[WordCount, ...]
    total_words: int
    unique_words: int


def _clean_stopwords(stopwords: Iterable[str]) -> frozenset[str]:
    cleaned: set[str] = set()
    for word in stopwords:
        if not isinstance(word, str):
            raise FrequencyError("stopword_invalid", "كلمات التوقف نصوص")
        normalized = normalize_word(word.strip())
        if normalized:
            cleaned.add(normalized)
    return frozenset(cleaned)


def analyze(texts: list[str], stopwords: Iterable[str] = (), top: int = 10) -> FrequencyReport:
    """يحلل تكرار الكلمات عبر نصوص: تطبيع، عدّ، وأوائل-كي حتمية."""
    if not isinstance(texts, list):
        raise FrequencyError("texts_invalid", "النصوص يجب أن تكون قائمة")
    if len(texts) > _MAX_TEXTS:
        raise FrequencyError("too_many_texts", "عدد النصوص يتجاوز السقف: " + str(_MAX_TEXTS))
    if not isinstance(top, int) or isinstance(top, bool) or top < 1 or top > _MAX_TOP:
        raise FrequencyError("top_invalid", "top عدد صحيح بين 1 و " + str(_MAX_TOP))
    for text in texts:
        if not isinstance(text, str):
            raise FrequencyError("text_invalid", "كل نص يجب أن يكون نصًا")
        if len(text) > _MAX_TEXT:
            raise FrequencyError("text_too_long", "نص أطول من السقف: " + str(_MAX_TEXT))
    stop = _clean_stopwords(stopwords)
    counts: dict[str, int] = {}
    total = 0
    for text in texts:
        for raw in _TOKEN_RE.findall(text):
            word = normalize_word(raw)
            if len(word) < _MIN_WORD or word in stop:
                continue
            counts[word] = counts.get(word, 0) + 1
            total += 1
            if len(counts) > _MAX_UNIQUE:
                raise FrequencyError("too_many_unique", "الكلمات الفريدة تتجاوز السقف: " + str(_MAX_UNIQUE))
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:top]
    return FrequencyReport(
        top=tuple(WordCount(word=word, count=count) for word, count in ranked),
        total_words=total,
        unique_words=len(counts),
    )


def coverage(report: FrequencyReport) -> tuple[int, int]:
    """حصة أعلى-كي من الإجمالي كسر مختزل حتمي."""
    if not isinstance(report, FrequencyReport):
        raise FrequencyError("report_invalid", "التغطية تتطلب FrequencyReport")
    import math
    covered = sum(item.count for item in report.top)
    if report.total_words == 0:
        return (0, 1)
    common = math.gcd(covered, report.total_words)
    return (covered // common, report.total_words // common)


def render_top(report: FrequencyReport, arabic_digits: bool = True) -> str:
    """يرندر أعلى الكلمات عربيًا بشكل حتمي."""
    if not isinstance(report, FrequencyReport):
        raise FrequencyError("report_invalid", "المُرندَر يتطلب FrequencyReport")
    import math
    numerator, denominator = coverage(report)
    head = (
        "أعلى الكلمات — قائمة: " + str(len(report.top))
        + " | إجمالي: " + str(report.total_words)
        + " | فريد: " + str(report.unique_words)
        + " | حصة: " + str(numerator) + "/" + str(denominator)
    )
    lines = [head]
    for rank, item in enumerate(report.top, start=1):
        count_text = str(item.count)
        rank_text = str(rank)
        if arabic_digits:
            count_text = count_text.translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))
            rank_text = rank_text.translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))
        lines.append(rank_text + ". " + item.word + " (" + count_text + ")")
    return "\n".join(lines)


__all__ = [
    "FrequencyError",
    "WordCount",
    "FrequencyReport",
    "normalize_word",
    "analyze",
    "coverage",
    "render_top",
]
