# -*- coding: utf-8 -*-
"""LOKY-079 — سجل تجارب المستخدم.

سجل تجارب A/B على تفضيلات المستخدم: نسختان (عادية/بديلة)، نتيجة لكل
استخدام، وقرار مبني على أرقام صريحة (نسبة نجاح + هامش ويلسون) لا على
انطباع. قرارات التبديل تتطلب حدًا أدنى من العينة قبل أي تغيير.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional

DEFAULT_MIN_SAMPLE = 8          # أقل عدد مقارنات قبل قرار تبديل
DEFAULT_WIN_MARGIN = 0.15       # أقل فرق في نسبة النجاح لتبديل افتراضي


@dataclass
class Experiment:
    """تجربة تفضيل واحدة: متغيران وسجل نتائج مقارن."""
    exp_id: str
    question: str
    variant_a: str                    # الافتراضي الحالي
    variant_b: str                    # البديل المرشح
    outcomes: List[Dict[str, object]] = field(default_factory=list)


class UserExperimentLog:
    """سجل التجارب: تسجيل نتائج وإحصاءات وقرارات بحدود صريحة."""

    def __init__(self, min_sample: int = DEFAULT_MIN_SAMPLE,
                 win_margin: float = DEFAULT_WIN_MARGIN) -> None:
        if min_sample < 1:
            raise ValueError("min_sample يجب أن يكون 1 على الأقل")
        self.min_sample = min_sample
        self.win_margin = win_margin
        self._exps: Dict[str, Experiment] = {}

    def start(self, exp_id: str, question: str, variant_a: str, variant_b: str) -> Experiment:
        if exp_id in self._exps:
            raise ValueError(f"تجربة مكررة: {exp_id}")
        e = Experiment(exp_id=exp_id, question=question, variant_a=variant_a, variant_b=variant_b)
        self._exps[exp_id] = e
        return e

    def record(self, exp_id: str, variant: str, success: bool) -> None:
        """تسجيل نتيجة استخدام واحدة لأحد المتغيرين بالاسم الصريح."""
        e = self._get(exp_id)
        if variant not in (e.variant_a, e.variant_b):
            raise ValueError(f"متغير غير معروف: {variant}. المعروفان: {e.variant_a}, {e.variant_b}")
        e.outcomes.append({"variant": variant, "success": bool(success)})

    def stats(self, exp_id: str) -> Dict[str, object]:
        """نسب النجاح لكل متغير + عدد العينة."""
        e = self._get(exp_id)
        out: Dict[str, object] = {"sample": len(e.outcomes)}
        for v in (e.variant_a, e.variant_b):
            rows = [o["success"] for o in e.outcomes if o["variant"] == v]
            out[v] = {"n": len(rows), "success_rate": round(sum(rows) / len(rows), 4) if rows else None}
        return out

    def wilson_interval(self, exp_id: str, variant: str, z: float = 1.96) -> Optional[tuple]:
        """فترة ويلسون الثقة لنسبة نجاح متغير (أو None لو بلا عينة)."""
        e = self._get(exp_id)
        rows = [o["success"] for o in e.outcomes if o["variant"] == variant]
        n = len(rows)
        if n == 0:
            return None
        p = sum(rows) / n
        denom = 1 + z * z / n
        center = (p + z * z / (2 * n)) / denom
        half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
        return (round(center - half, 4), round(center + half, 4))

    def decide(self, exp_id: str) -> Dict[str, object]:
        """قرار صريح: أبقِ الافتراضي/بدّل/عينة غير كافية — بأسباب أرقامية."""
        e = self._get(exp_id)
        s = self.stats(exp_id)
        if s["sample"] < self.min_sample:
            return {
                "decision": "insufficient_sample",
                "reason": f"العينة {s['sample']} أقل من الحد {self.min_sample}",
                "keep": e.variant_a,
            }
        ra = s[e.variant_a]["success_rate"]
        rb = s[e.variant_b]["success_rate"]
        if rb is not None and ra is not None and rb - ra >= self.win_margin:
            return {
                "decision": "switch_to_b",
                "reason": f"البديل أفضل بفارق {round(rb - ra, 4)} ≥ {self.win_margin}",
                "keep": e.variant_b,
            }
        return {
            "decision": "keep_a",
            "reason": f"لا فارق كافٍ: أ={ra} ب={rb} (الحد {self.win_margin})",
            "keep": e.variant_a,
        }

    def finished_experiments(self) -> List[str]:
        """التجارب التي وصلت لعينة كافية (مرشحة للقرار)."""
        return [eid for eid, e in self._exps.items() if len(e.outcomes) >= self.min_sample]

    def _get(self, exp_id: str) -> Experiment:
        if exp_id not in self._exps:
            raise KeyError(f"تجربة غير موجودة: {exp_id}")
        return self._exps[exp_id]
