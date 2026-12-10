# -*- coding: utf-8 -*-
"""LOKY-081 — الإدراك الزمني والتنبؤ بسير العمل.

من أحداث مختومة زمنيًا (خطوة سير عمل + طابع زمني) يحسب:
(1) مدة كل خطوة تاريخيًا، (2) التسلسل النمطي للخطوات،
(3) توقع الخطوة التالية ووقت الانتهاء المتوقع (بالوسيط، لا المتوسط،
لأن الوسيط أصلب ضد الشواذ). الساعة مُحقونة للاختبار. لا يراقب النظام
بنفسه: يستقبل الأحداث جاهزة.
"""
from __future__ import annotations

import statistics
from collections import Counter
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional


@dataclass
class WorkflowEvent:
    """حدث واحد: خطوة في سير عمل، وطابع زمني بالثواني."""
    step: str
    timestamp: float


class TemporalPerception:
    """إدراك زمني: يتعلم المدد والتسلسلات من الأحداث ويتنبأ صريحًا."""

    def __init__(self, now_fn: Optional[Callable[[], float]] = None) -> None:
        self._now = now_fn
        self._events: List[WorkflowEvent] = []

    def now(self) -> float:
        if self._now is None:
            raise RuntimeError("لا ساعة متاحة: مرّر now_fn عند الإنشاء")
        return self._now()

    def observe(self, step: str, timestamp: Optional[float] = None) -> WorkflowEvent:
        """تسجيل حدث. بلا طابع زمني = الساعة المحقونة الآن."""
        ts = timestamp if timestamp is not None else self.now()
        if self._now is None and self._events and ts < self._events[-1].timestamp:
            raise ValueError(
                f"\u0637\u0627\u0628\u0639 \u0632\u0645\u0646\u064a \u0623\u0642\u062f\u0645 \u0645\u0646 \u0622\u062e\u0631 \u062d\u062f\u062b: {ts} \u062b\u0645 {self._events[-1].timestamp}"
            )
        ev = WorkflowEvent(step=step, timestamp=ts)
        idx = len(self._events)
        while idx > 0 and self._events[idx - 1].timestamp > ts:
            idx -= 1
        self._events.insert(idx, ev)
        return ev

    # ---------- التعلم ----------

    def step_durations(self) -> Dict[str, List[float]]:
        """مدد كل خطوة (فرق الطوابع الزمنية بين بدايتها وحدوث الخطوة التالية)."""
        durs: Dict[str, List[float]] = {}
        for i in range(len(self._events) - 1):
            a, b = self._events[i], self._events[i + 1]
            d = b.timestamp - a.timestamp
            if d < 0:
                raise ValueError(f"طوابع زمنية غير مرتبة عند الحدث {i}: {a.timestamp} ثم {b.timestamp}")
            durs.setdefault(a.step, []).append(d)
        return durs

    def median_duration(self, step: str) -> Optional[float]:
        """المدة الوسيطية لخطوة (أصلب من المتوسط ضد الشواذ)."""
        ds = self.step_durations().get(step, [])
        return round(statistics.median(ds), 4) if ds else None

    def typical_sequence(self) -> List[str]:
        """أشهر انتقال متتالٍ بين الخطوات (bigram الأكثر تكرارًا ثم تبعها)."""
        trans = Counter(
            (self._events[i].step, self._events[i + 1].step)
            for i in range(len(self._events) - 1)
        )
        chain: List[str] = []
        if not trans:
            return chain
        first = self._events[0].step
        cur = first
        seen = {cur}
        while True:
            nxt = None
            best = -1
            for (a, b), n in trans.items():
                if a == cur and b not in seen and n > best:
                    best, nxt = n, b
            if nxt is None:
                break
            chain.append(nxt)
            seen.add(nxt)
            cur = nxt
        return chain

    # ---------- التنبؤ ----------

    def predict_next(self, current_step: str) -> Optional[str]:
        """الخطوة التالية الأكثر تكرارًا بعد الخطوة الحالية."""
        trans = Counter(
            (self._events[i].step, self._events[i + 1].step)
            for i in range(len(self._events) - 1)
            if self._events[i].step == current_step
        )
        if not trans:
            return None
        return trans.most_common(1)[0][0][1]

    def predict_eta(self, done_steps: List[str]) -> Dict[str, Optional[float]]:
        """وقت انتهاء متوقع لسير عمل: مجموع وسطائ المدد للخطوات المتبقية.

        done_steps: الخطوات المنجزة في المرة الحالية. المتبقي = التسلسل
        النمطي ناقص المنجز، والوقت = مجموع وسطائها من الآن.
        """
        if self._now is None:
            raise RuntimeError("لا ساعة متاحة: مرّر now_fn عند الإنشاء")
        typical = self.typical_sequence()
        remaining = [s for s in typical if s not in done_steps]
        eta = 0.0
        unknown: List[str] = []
        for s in remaining:
            med = self.median_duration(s)
            if med is None:
                unknown.append(s)
            else:
                eta += med
        return {
            "remaining_steps": remaining,
            "eta_seconds": round(eta, 4) if remaining else 0.0,
            "unknown_durations": unknown,
            "now": self.now(),
        }
