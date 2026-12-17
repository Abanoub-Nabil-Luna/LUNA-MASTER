"""Levenshtein edit distance with an early-exit cap (pure, bounded).

Computes exact edit distance (insert/delete/substitute each cost 1) with an
optional cutoff: البحث يعلن "أبعد من السقف" بدل إنهاء الحساب كاملًا، فلا
تكلفة زائدة ولا نتيجة خادعة. مفيد لمطابقة الأسماء القريبة وتصحيح الإملاء
الخفيف داخل LUNA. بلا اعتماديات وبحدود صارمة.

Design:
- صف واحد من الجدول (تحسين ذاكرة قياسي) — النتيجة مطابقة للتعريف تمامًا؛
- capped_distance(a, b, max_distance): عدد صحيح أو None عند تجاوز السقف؛
- similar_within: حكم منطقي بمسافة نسبية للطول الأطول؛
- closest_match: أفضل مرشح من قائمة بترتيب حتمي (المسافة ثم المعرف)؛
- كل الأخطاء بأكواد واضحة.
"""
from __future__ import annotations

from dataclasses import dataclass

# حدود صارمة.
_MAX_LENGTH = 2_000
_MAX_CUTOFF = 100


class DistanceError(ValueError):
    """خطأ حساب مسافة التحرير: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _checked(text: str, code: str) -> str:
    if not isinstance(text, str):
        raise DistanceError(code, "المدخل يجب أن يكون نصًا")
    if len(text) > _MAX_LENGTH:
        raise DistanceError("text_too_long", "النص أطول من السقف: " + str(_MAX_LENGTH))
    return text


def capped_distance(first: str, second: str, max_distance: int | None = None) -> int | None:
    """مسافة Levenshtein الدقيقة، أو None عند تجاوز السقف مبكرًا."""
    first = _checked(first, "first_invalid")
    second = _checked(second, "second_invalid")
    if max_distance is not None:
        if not isinstance(max_distance, int) or isinstance(max_distance, bool) or max_distance < 0 or max_distance > _MAX_CUTOFF:
            raise DistanceError("cutoff_invalid", "السقف عدد صحيح بين 0 و " + str(_MAX_CUTOFF))
        if abs(len(first) - len(second)) > max_distance:
            return None
    if first == second:
        return 0
    previous = list(range(len(second) + 1))
    for i, left_char in enumerate(first, start=1):
        current = [i]
        row_min = i
        for j, right_char in enumerate(second, start=1):
            substitution = previous[j - 1] + (left_char != right_char)
            deletion = previous[j] + 1
            insertion = current[j - 1] + 1
            best = min(substitution, deletion, insertion)
            current.append(best)
            if best < row_min:
                row_min = best
        if max_distance is not None and row_min > max_distance:
            return None
        previous = current
    distance = previous[-1]
    if max_distance is not None and distance > max_distance:
        return None
    return distance


def similar_within(first: str, second: str, max_ratio: float = 0.2) -> bool:
    """هل النصان متقاربان؟ السماحية نسبة من طول الأطول (0..1)."""
    if not isinstance(max_ratio, (int, float)) or isinstance(max_ratio, bool) or not (0.0 <= max_ratio <= 1.0):
        raise DistanceError("ratio_invalid", "السماحية نسبة بين 0 و 1")
    first = _checked(first, "first_invalid")
    second = _checked(second, "second_invalid")
    longest = max(len(first), len(second))
    if longest == 0:
        return True
    allowed = int(longest * max_ratio)
    distance = capped_distance(first, second, max_distance=allowed)
    return distance is not None


@dataclass(frozen=True)
class CandidateMatch:
    """مرشح مطابق: معرفه ومسافته الدقيقة."""

    candidate_id: str
    distance: int


def closest_match(target: str, candidates: list[tuple[str, str]], max_distance: int | None = None) -> CandidateMatch | None:
    """أقرب مرشح حتميًا: المسافة ثم المعرف؛ بلا مرشح مقبول يعيد None."""
    target = _checked(target, "target_invalid")
    if not isinstance(candidates, list):
        raise DistanceError("candidates_invalid", "المرشحون قائمة أزواج")
    if len(candidates) > 500:
        raise DistanceError("too_many_candidates", "المرشحون يتجاوزون السقف: 500")
    matches: list[CandidateMatch] = []
    for candidate_id, text in candidates:
        if not isinstance(candidate_id, str) or not candidate_id:
            raise DistanceError("candidate_id_invalid", "معرف المرشح نص غير فارغ")
        distance = capped_distance(target, _checked(text, "candidate_invalid"), max_distance=max_distance)
        if distance is not None:
            matches.append(CandidateMatch(candidate_id=candidate_id, distance=distance))
    if not matches:
        return None
    matches.sort(key=lambda match: (match.distance, match.candidate_id))
    return matches[0]


__all__ = [
    "DistanceError",
    "CandidateMatch",
    "capped_distance",
    "similar_within",
    "closest_match",
]
