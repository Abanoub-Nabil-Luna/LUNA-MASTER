# -*- coding: utf-8 -*-
"""مقاييس الأدوات (النظام 52) — تجميع استدعاءات أدوات الوكيل في بطاقات.

الوكيل ينادي أدوات كثيرًا؛ هذه الوحدة تلخّص سجل الاستدعاءات إلى بطاقات
لكل أداة: عدد، نجاح، فشل، زمن متوسط (من المدد المسجلة لا من ساعة)،
أعلى متأخر — مع حدود صوتية وحتمية وبلا I/O.

العقد:
- حدث استدعاء: {tool, ok, duration_ms} — المدة اختيارية.
- البطاقة: {tool, calls, successes, failures, avg_ms, max_ms, error_rate}.
- avg تُقرّب لخانتين؛ أداة بلا مدد ⇒ avg/max صفر.
- error_rate = failures/calls؛ سجل فارغ ⇒ بطاقات فارغة مع تقرير صحيح.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping

__all__ = ["ToolMetricsError", "ToolCard", "summarize_tool_calls", "noisiest_tools"]


class ToolMetricsError(ValueError):
    """سجل مقاييس غير صالح — رسائل عربية صريحة."""


@dataclass(frozen=True)
class ToolCard:
    """بطاقة أداة: الاستخدام والصحة في صف واحد."""

    tool: str
    calls: int
    successes: int
    failures: int
    avg_ms: float
    max_ms: float

    @property
    def error_rate(self) -> float:
        return round(self.failures / self.calls, 4) if self.calls else 0.0

    def to_dict(self) -> dict:
        return {"tool": self.tool, "calls": self.calls, "successes": self.successes,
                "failures": self.failures, "avg_ms": self.avg_ms, "max_ms": self.max_ms,
                "error_rate": self.error_rate}


def summarize_tool_calls(events: Iterable) -> dict:
    """يلخّص أحداث الاستدعاء إلى بطاقات مرتبة حسب الاسم — التالف يتخطى ويُحصى."""
    grouped: dict = {}
    skipped: list = []
    for index, event in enumerate(events):
        if not isinstance(event, Mapping):
            skipped.append(f"{index}: ليس خريطة")
            continue
        tool = str(event.get("tool", "")).strip()
        if not tool:
            skipped.append(f"{index}: بلا أداة")
            continue
        ok = event.get("ok")
        if not isinstance(ok, bool):
            skipped.append(f"{index}: نتيجة غير بولية")
            continue
        duration = event.get("duration_ms")
        duration_value = None
        if duration is not None:
            if not isinstance(duration, (int, float)) or isinstance(duration, bool) or duration < 0:
                skipped.append(f"{index}: مدة غير صالحة")
                continue
            duration_value = float(duration)
        bucket = grouped.setdefault(tool, {"calls": 0, "successes": 0, "durations": []})
        bucket["calls"] += 1
        if ok:
            bucket["successes"] += 1
        if duration_value is not None:
            bucket["durations"].append(duration_value)

    cards: list = []
    for tool in sorted(grouped):
        data = grouped[tool]
        durations = data["durations"]
        failures = data["calls"] - data["successes"]
        avg = round(sum(durations) / len(durations), 2) if durations else 0.0
        cards.append(ToolCard(
            tool=tool,
            calls=data["calls"],
            successes=data["successes"],
            failures=failures,
            avg_ms=avg,
            max_ms=max(durations) if durations else 0.0,
        ))
    return {"cards": cards, "skipped": skipped, "tools": len(cards)}


def noisiest_tools(cards: Iterable, top: int = 3) -> list:
    """أعلى الأدوات استدعاءً — حتمي: calls تنازلي ثم الاسم تصاعدي."""
    if not isinstance(top, int) or top < 1:
        raise ToolMetricsError(f"حجم القمة غير صالح: {top!r}")
    ordered = sorted(cards, key=lambda card: (-card.calls, card.tool))
    return ordered[:top]
