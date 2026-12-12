# -*- coding: utf-8 -*-
"""LOKY-138 — مختبر قياس الذكاء والأداء.

عدة قياس محلية صريحة: مهام مسجلة بمعيّر تقييم محقون (المتصل يحدد كيف
تُحتسب النتيجة)، تشغيل مجموعة مهام عبر منفّذ محقون، درجات لكل قدرة،
ومقارنة مع خط أساس محفوظ لكشف التراجع بأسباب صريحة. لا يشغّل نموذجًا
بنفسه ولا يتصل بشيء.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

GRADER_PASS = 1.0


@dataclass
class BenchTask:
    """مهمة قياس: مدخلات + معيّر نتيجة محقون + قدرة تتبعها."""
    task_id: str
    prompt: str
    capability: str
    grader: Callable[[object], float]   # النتيجة 0..1 من مخرجات المنفذ


@dataclass
class RunResult:
    """حصيلة تشغيل مجموعة مهام."""
    scores: Dict[str, float] = field(default_factory=dict)          # task → score
    by_capability: Dict[str, float] = field(default_factory=dict)   # قدرة → متوسط
    total_average: float = 0.0
    failed_tasks: List[str] = field(default_factory=list)


class CapabilityBenchmark:
    """مختبر القياس: تسجيل مهام، تشغيل محقون، مقارنة بخط أساس."""

    def __init__(self) -> None:
        self._tasks: Dict[str, BenchTask] = {}
        self._baseline: Optional[RunResult] = None

    def register(self, task: BenchTask) -> None:
        if task.task_id in self._tasks:
            raise ValueError(f"مهمة قياس مكررة: {task.task_id}")
        self._tasks[task.task_id] = task

    def run(self, executor: Callable[[str, str], object],
            task_ids: Optional[List[str]] = None) -> RunResult:
        """تشغيل المهام عبر منفذ محقن وتجميع الدرجات.

        executor(prompt, capability) → مخرجات تُمرر للمعيّر.
        فشل معيّر أو منفذ لمهمة = مهمة فاشلة موثقة، لا انهيار.
        """
        ids = task_ids if task_ids is not None else sorted(self._tasks)
        res = RunResult()
        caps: Dict[str, List[float]] = {}
        for tid in ids:
            t = self._tasks.get(tid)
            if t is None:
                res.failed_tasks.append(tid)
                continue
            try:
                raw = executor(t.prompt, t.capability)
                score = float(t.grader(raw))
                if not 0.0 <= score <= 1.0:
                    raise ValueError(f"درجة خارج 0..1: {score}")
            except Exception:   # noqa: BLE001 — الفشل موثق لا منهار
                res.failed_tasks.append(tid)
                continue
            res.scores[tid] = round(score, 4)
            caps.setdefault(t.capability, []).append(score)
        for cap, vals in sorted(caps.items()):
            res.by_capability[cap] = round(sum(vals) / len(vals), 4)
        if res.scores:
            res.total_average = round(sum(res.scores.values()) / len(res.scores), 4)
        return res

    def save_baseline(self, result: RunResult) -> None:
        """حفظ خط أساس للمقارنة القادمة."""
        self._baseline = result

    def compare_to_baseline(self, current: RunResult) -> Dict[str, object]:
        """مقارنة بخط الأساس: تحسن/تراجع لكل قدرة بأسباب صريحة."""
        if self._baseline is None:
            raise ValueError("لا خط أساس محفوظًا: شغّل واحفظه أولًا")
        deltas: Dict[str, float] = {}
        regressions: List[str] = []
        for cap, cur in current.by_capability.items():
            base = self._baseline.by_capability.get(cap)
            if base is None:
                deltas[cap] = cur
                continue
            d = round(cur - base, 4)
            deltas[cap] = d
            if d < 0:
                regressions.append(f"قدرة «{cap}» تراجعت بـ{abs(d)}")
        return {
            "deltas": deltas,
            "total_delta": round(current.total_average - self._baseline.total_average, 4),
            "regressions": regressions,
            "verdict": "regressed" if regressions else "ok",
        }
