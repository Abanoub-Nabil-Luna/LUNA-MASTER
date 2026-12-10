# -*- coding: utf-8 -*-
"""LOKY-071 — الحلول المتوازية.

منسّق محاولات حل متوازية منطقيًا: يولّد مرشحين من مولّد محقون، ينفذهم
عبر منفّذ محقن (المتصل يحدد هل هو تسلسل أم خيوط حقيقية)، يجمع النتائج
والأخطاء، ويعلن الفائز بمُسجِّل تقييم محقون. كل شيء موثق ومقارَن، ولا
ينفذ شيئًا بنفسه.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, Generic, List, Optional, TypeVar

T = TypeVar("T")


@dataclass
class Attempt(Generic[T]):
    """محاولة حل واحدة: مرشح + نتيجة أو خطأ."""
    candidate_id: str
    candidate_desc: str
    result: Optional[T] = None
    error: Optional[str] = None
    score: Optional[float] = None

    @property
    def ok(self) -> bool:
        return self.error is None


@dataclass
class ParallelOutcome(Generic[T]):
    """حصيلة كاملة: محاولات + الفائز بأسبابه."""
    attempts: List[Attempt[T]] = field(default_factory=list)
    winner: Optional[str] = None
    reasons: List[str] = field(default_factory=list)


class ParallelSolutions(Generic[T]):
    """منسّق الحلول المتوازية: توليد → تنفيذ محقون → تقييم محقون → فائز."""

    def __init__(
        self,
        generator: Callable[[str], List[Dict[str, str]]],
        executor: Callable[[Dict[str, str]], T],
        scorer: Callable[[T], float],
    ) -> None:
        """
        generator(task) → [{id, description}, ...] مرشحون
        executor(candidate) → نتيجة (يطلق استثناء عند الفشل)
        scorer(result) → درجة أعلى أفضل
        """
        self._generate = generator
        self._execute = executor
        self._score = scorer

    def solve(self, task: str, max_attempts: int = 5) -> ParallelOutcome[T]:
        """تشغيل الدورة كاملة مع توثيق كل محاولة. الفائز = أعلى درجة ناجحة."""
        if max_attempts < 1:
            raise ValueError("max_attempts يجب أن يكون 1 على الأقل")
        candidates = self._generate(task)
        if not candidates:
            raise ValueError(f"المولّد لم ينتج مرشحين للمهمة: {task}")
        outcome = ParallelOutcome[T]()
        best_score: Optional[float] = None
        for cand in candidates[:max_attempts]:
            att: Attempt[T] = Attempt(
                candidate_id=cand.get("id", "?"),
                candidate_desc=cand.get("description", ""),
            )
            try:
                att.result = self._execute(cand)
                att.score = float(self._score(att.result))
            except Exception as e:   # noqa: BLE001 — الفشل نتيجة موثقة لا انهيار
                att.error = f"{type(e).__name__}: {e}"
            outcome.attempts.append(att)
            if att.ok and (best_score is None or att.score > best_score):
                best_score = att.score
                outcome.winner = att.candidate_id
        # أسباب صريحة
        failed = [a.candidate_id for a in outcome.attempts if not a.ok]
        if failed:
            outcome.reasons.append(f"فشل {len(failed)} مرشحين: {failed}")
        if outcome.winner is None:
            outcome.reasons.append("كل المرشحين فشلوا: لا فائز")
        else:
            w = next(a for a in outcome.attempts if a.candidate_id == outcome.winner)
            outcome.reasons.append(
                f"الفائز {w.candidate_id} بدرجة {w.score} من {len(outcome.attempts)} محاولات"
            )
        return outcome

    def comparison_table(self, outcome: ParallelOutcome[T]) -> List[Dict[str, object]]:
        """جدول مقارنة موثق لكل المحاولات (للعرض أو السجل)."""
        return [
            {
                "id": a.candidate_id,
                "ok": a.ok,
                "score": a.score,
                "error": a.error,
            }
            for a in outcome.attempts
        ]
