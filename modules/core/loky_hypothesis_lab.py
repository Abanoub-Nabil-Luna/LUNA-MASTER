# -*- coding: utf-8 -*-
"""LOKY-111 — مولّد الفرضيات واختبارها.

يولّد فرضيات مرشحة من ملاحظات مرقّمة (متغير/قيمة + نتيجة)، يدير دورة
حياة الفرضية (مرشحة → قيد الاختبار → مؤكدة/منتفية/غير حاسمة) بمعايير
صريحة معلنة، ويمنع تأكيد فرضية قبل حد أدنى من الاختبارات المستقلة.
حتمي بالكامل: لا يستنتج سببية من ارتباط، ويصرّح بذلك.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

CANDIDATE = "candidate"
TESTING = "testing"
CONFIRMED = "confirmed"
REFUTED = "refuted"
INCONCLUSIVE = "inconclusive"

DEFAULT_MIN_TESTS = 5          # أقل عدد اختبارات مستقلة قبل أي حكم
DEFAULT_CONFIRM_RATE = 0.8     # نسبة النجاح المطلوبة للتأكيد
DEFAULT_REFUTE_RATE = 0.25     # تحتها: انتفاء


@dataclass
class Hypothesis:
    """فرضية واحدة: علاقة مرشحة بين عامل ونتيجة، وحالتها وأدلة اختبارها."""
    hyp_id: str
    statement: str
    factor: str                 # العامل المقترح
    outcome: str                # النتيجة المتوقعة
    status: str = CANDIDATE
    tests: List[Dict[str, object]] = field(default_factory=list)
    # ملاحظة: الارتباط ليس سببية — يُصرّح بذلك في كل حكم


class HypothesisLab:
    """مختبر الفرضيات: توليد من ملاحظات، إدارة اختبار، أحكام بمعايير معلنة."""

    def __init__(self, min_tests: int = DEFAULT_MIN_TESTS,
                 confirm_rate: float = DEFAULT_CONFIRM_RATE,
                 refute_rate: float = DEFAULT_REFUTE_RATE) -> None:
        if min_tests < 1:
            raise ValueError("min_tests يجب أن يكون 1 على الأقل")
        self.min_tests = min_tests
        self.confirm_rate = confirm_rate
        self.refute_rate = refute_rate
        self._hyps: Dict[str, Hypothesis] = {}

    # ---------- التوليد ----------

    def generate_from_observations(self, obs: List[Tuple[str, str, bool]]) -> List[Hypothesis]:
        """توليد فرضيات مرشحة من ملاحظات (عامل, نتيجة, حدثت؟).

        القاعدة: كل عامل ارتبط بنتيجة في كل الملاحظات = مرشح صريح.
        الارتباط هنا مجرد مرشح للاختبار، ليس إثباتًا.
        """
        pairs: Dict[Tuple[str, str], List[bool]] = defaultdict(list)
        for factor, outcome, happened in obs:
            pairs[(factor, outcome)].append(happened)
        out: List[Hypothesis] = []
        n = 1
        for (factor, outcome), flags in sorted(pairs.items()):
            if flags and all(flags):
                hyp_id = f"H{n:03d}"
                n += 1
                h = Hypothesis(
                    hyp_id=hyp_id,
                    statement=f"العامل «{factor}» يؤدي إلى «{outcome}»",
                    factor=factor, outcome=outcome,
                )
                self._hyps[hyp_id] = h
                out.append(h)
        return out

    # ---------- إدارة الاختبار ----------

    def get(self, hyp_id: str) -> Hypothesis:
        if hyp_id not in self._hyps:
            raise KeyError(f"فرضية غير موجودة: {hyp_id}")
        return self._hyps[hyp_id]

    def list_by_status(self, status: str) -> List[Hypothesis]:
        return [h for h in self._hyps.values() if h.status == status]

    def start_testing(self, hyp_id: str) -> Hypothesis:
        h = self.get(hyp_id)
        if h.status != CANDIDATE:
            raise ValueError(f"الفرضية بحالة {h.status}، لا تُبدأ اختبارها من جديد")
        h.status = TESTING
        return h

    def record_test(self, hyp_id: str, expected: bool, independent: bool = True) -> Dict[str, object]:
        """تسجيل اختبار واحد. الاختبار غير المستقل يُحسب لكن بعلامة صريحة."""
        h = self.get(hyp_id)
        h.tests.append({"expected": bool(expected), "independent": bool(independent)})
        return {"tests": len(h.tests), "status": h.status}

    def judge(self, hyp_id: str) -> Dict[str, object]:
        """حكم صريح بمعايير معلنة. بلا عينة كافية = غير حاسمة دائمًا."""
        h = self.get(hyp_id)
        total = len(h.tests)
        if total < self.min_tests:
            return {
                "verdict": INCONCLUSIVE,
                "reason": f"الاختبارات {total} أقل من الحد {self.min_tests}",
                "causality_note": "الارتباط ليس سببية",
            }
        if any(not t["independent"] for t in h.tests):
            return {
                "verdict": INCONCLUSIVE,
                "reason": "يوجد اختبارات غير مستقلة في العينة",
                "causality_note": "الارتباط ليس سببية",
            }
        rate = sum(1 for t in h.tests if t["expected"]) / total
        if rate >= self.confirm_rate:
            verdict = CONFIRMED
            reason = f"نسبة التحقق {rate:.2f} ≥ {self.confirm_rate}"
        elif rate <= self.refute_rate:
            verdict = REFUTED
            reason = f"نسبة التحقق {rate:.2f} ≤ {self.refute_rate}"
        else:
            verdict = INCONCLUSIVE
            reason = f"نسبة التحقق {rate:.2f} بين الحدّين"
        h.status = verdict
        return {"verdict": verdict, "reason": reason, "rate": round(rate, 4),
                "causality_note": "الارتباط ليس سببية: التأكيد يتطلب آلية تفسير منفصلة"}

    def stats(self) -> Dict[str, int]:
        out: Dict[str, int] = {}
        for h in self._hyps.values():
            out[h.status] = out.get(h.status, 0) + 1
        return out
