"""Arabic sentence splitter with declared rules and bounds (pure).

Splits Arabic/English text into sentences with explicit, testable rules:
نهايات الجمل (. ! ? ؟ …) مع منع القطع بعد الاختصارات المعتمدة، ومعالجة
النقاط المتتالية، وحدود صارمة على الطول والعدد. النتيجة حتمية: نفس النص
يعيد نفس الجمل دائمًا.

Design:
- abbreviations: قائمة مغلقة (د.، م.، إلخ) لا تُقطع بعدها؛
- split_sentences: جمع النهايات المتتالية في نهاية واحدة، وتجاهل الفارغ؛
- سقف جمل ونص؛ أخطاء بأكواد واضحة؛
- sentence_lengths: عدّ كلمات لكل جملة (لإحصاءات القراءة).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# حدود صارمة.
_MAX_TEXT = 100_000
_MAX_SENTENCES = 2_000
_MAX_SENTENCE = 5_000

_TERMINATORS = ".!?؟…"
_ABBREVIATIONS = ("د.", "أ.د.", "م.", "إلخ.", "ص.ف.", "هـ.", "م.ب.")
_WHITESPACE_RE = re.compile(r"\s+")


class SentenceError(ValueError):
    """خطأ تقسيم الجمل: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _ends_with_abbreviation(chunk: str) -> bool:
    """هل تنتهي القطعة باختصار معتمد (لا تُقطع بعده)؟"""
    stripped = chunk.rstrip()
    return any(stripped.endswith(abbreviation) for abbreviation in _ABBREVIATIONS)


@dataclass(frozen=True)
class SentenceSplit:
    """نتيجة التقسيم: الجمل + عدد النهايات المستهلكة."""

    sentences: tuple[str, ...]
    terminators_used: int


def split_sentences(text: str) -> SentenceSplit:
    """يقسم نصًا إلى جمل بقواعد معلنة وحتمية."""
    if not isinstance(text, str):
        raise SentenceError("text_invalid", "النص يجب أن يكون نصًا")
    if len(text) > _MAX_TEXT:
        raise SentenceError("text_too_long", "النص أطول من السقف: " + str(_MAX_TEXT))
    sentences: list[str] = []
    terminators_used = 0
    current: list[str] = []
    previous_char = ""
    for char in text:
        if char in _TERMINATORS:
            if previous_char in _TERMINATORS:
                # نهاية متتالية: تُستهلك مع نفس الجملة بلا قطع جديد.
                terminators_used += 1
                continue
            current.append(char)
            terminators_used += 1
            chunk = "".join(current)
            if _ends_with_abbreviation(chunk):
                current = [chunk]
                previous_char = char
                continue
            sentence = _WHITESPACE_RE.sub(" ", chunk).strip()
            if sentence:
                if len(sentence) > _MAX_SENTENCE:
                    raise SentenceError("sentence_too_long", "جملة أطول من السقف: " + str(_MAX_SENTENCE))
                sentences.append(sentence)
                if len(sentences) > _MAX_SENTENCES:
                    raise SentenceError("too_many_sentences", "عدد الجمل يتجاوز السقف: " + str(_MAX_SENTENCES))
            current = []
            previous_char = char
            continue
        current.append(char)
        previous_char = char
    tail = _WHITESPACE_RE.sub(" ", "".join(current)).strip()
    if tail:
        sentences.append(tail)
    return SentenceSplit(sentences=tuple(sentences), terminators_used=terminators_used)


def sentence_lengths(sentences: tuple[str, ...]) -> tuple[int, ...]:
    """عدد كلمات كل جملة (لإحصاءات القراءة) بترتيبها."""
    if not isinstance(sentences, tuple):
        raise SentenceError("sentences_invalid", "المدخل مجموعة جمل")
    for sentence in sentences:
        if not isinstance(sentence, str):
            raise SentenceError("sentence_invalid", "كل جملة نص")
    return tuple(len(_WHITESPACE_RE.sub(" ", sentence).split()) for sentence in sentences)


def longest_sentence_index(sentences: tuple[str, ...]) -> int | None:
    """فهرس أطول جملة بالكلمات؛ التعادل للأول ظهورًا؛ فارغ = None."""
    lengths = sentence_lengths(sentences)
    if not lengths:
        return None
    best = 0
    for index, length in enumerate(lengths):
        if length > lengths[best]:
            best = index
    return best


__all__ = [
    "SentenceError",
    "SentenceSplit",
    "split_sentences",
    "sentence_lengths",
    "longest_sentence_index",
]
