"""Metrics registry: named counters and bounded distributions (pure).

A small honest metrics layer for LUNA internals: عدادات تزيد بوحدات صحيحة
موجبة، وتوزيعات محدودة (سقف عينات، منزلة عشرية واحدة محسوبة لا مقربة
عشوائيًا)، ولمحة حتمية مرتبة بالأسماء. لا خيوط ولا مؤقتات خفية — المستدعي
يمرر الزمن والقيم، والسجل يحفظ ويحسب بدقة.

Design:
- counter(name): زيادة بمقدار موجب؛ الاسم بنمط صارم؛
- observe(name, value): توزيع بعينات محدودة (آخر سقف)، معدّل/أدنى/أقصى
  محسوبة بدقة عند الطلب؛
- snapshot(): قواميس حتمية بترتيب الأسماء؛
- render_metrics: عرض عربي حتمي.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# حدود صارمة.
_MAX_METRICS = 100
_MAX_NAME = 60
_NAME_RE = re.compile(r"^[a-z][a-z0-9_.]{2,59}$")
_MAX_VALUE = 10 ** 12
_MAX_SAMPLES = 100


class MetricsError(ValueError):
    """خطأ سجل المقاييس: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _checked_name(name: str) -> str:
    if not isinstance(name, str) or not _NAME_RE.match(name):
        raise MetricsError("name_invalid", "اسم المقياس يجب أن يطابق النمط " + _NAME_RE.pattern)
    return name


def _checked_value(value: int, code: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or abs(value) > _MAX_VALUE:
        raise MetricsError(code, "القيمة عدد صحيح ضمن السقف: " + str(_MAX_VALUE))
    return value


@dataclass
class _Distribution:
    """توزيع محدود: آخر عينات فقط (الأقدم يُنسى حتمًا)."""

    samples: list[int] = field(default_factory=list)

    def add(self, value: int, capacity: int) -> None:
        self.samples.append(value)
        if len(self.samples) > capacity:
            del self.samples[0]

    def stats(self) -> dict[str, int]:
        if not self.samples:
            return {"count": 0, "min": 0, "max": 0, "avg": 0}
        total = sum(self.samples)
        return {
            "count": len(self.samples),
            "min": min(self.samples),
            "max": max(self.samples),
            "avg": total // len(self.samples),
        }


class MetricsRegistry:
    """سجل مقاييس: عدادات وتوزيعات بأسماء فريدة وحدود صارمة."""

    def __init__(self, max_samples: int = _MAX_SAMPLES) -> None:
        if not isinstance(max_samples, int) or isinstance(max_samples, bool) or max_samples < 1 or max_samples > _MAX_SAMPLES:
            raise MetricsError("max_samples_invalid", "سقف العينات عدد صحيح بين 1 و " + str(_MAX_SAMPLES))
        self._max_samples = max_samples
        self._counters: dict[str, int] = {}
        self._distributions: dict[str, _Distribution] = {}

    # -- العدادات -----------------------------------------------------------------

    def increment(self, name: str, amount: int = 1) -> int:
        """يزيد عدادًا بمقدار موجب ويعيد قيمته الجديدة."""
        _checked_name(name)
        _checked_value(amount, "amount_invalid")
        if amount < 1:
            raise MetricsError("amount_invalid", "المقدار موجب على الأقل")
        if name not in self._counters and len(self._counters) + len(self._distributions) >= _MAX_METRICS:
            raise MetricsError("capacity_full", "سقف المقاييس ممتلئ: " + str(_MAX_METRICS))
        self._counters[name] = self._counters.get(name, 0) + amount
        return self._counters[name]

    def counter_value(self, name: str) -> int:
        """قيمة عداد (0 لغير الموجود — القراءة لا تنشئ)."""
        _checked_name(name)
        return self._counters.get(name, 0)

    # -- التوزيعات -----------------------------------------------------------------

    def observe(self, name: str, value: int) -> None:
        """يسجل عينة في توزيع مسمى (العدادات والتوزيعات معزولة بالاسم)."""
        _checked_name(name)
        _checked_value(value, "value_invalid")
        if value < 0:
            raise MetricsError("value_negative", "عينات التوزيع غير سالبة")
        if name in self._counters:
            raise MetricsError("name_kind_conflict", "الاسم عداد لا توزيع: " + name)
        if name not in self._distributions and len(self._counters) + len(self._distributions) >= _MAX_METRICS:
            raise MetricsError("capacity_full", "سقف المقاييس ممتلئ: " + str(_MAX_METRICS))
        self._distributions.setdefault(name, _Distribution()).add(value, self._max_samples)

    def distribution_stats(self, name: str) -> dict[str, int]:
        """إحصاء توزيع: count/min/max/avg بحساب صحيح دقيق."""
        _checked_name(name)
        distribution = self._distributions.get(name)
        if distribution is None:
            return {"count": 0, "min": 0, "max": 0, "avg": 0}
        return distribution.stats()

    # -- اللقطات ------------------------------------------------------------------

    def snapshot(self) -> dict[str, dict[str, int]]:
        """لمحة حتمية: كل العدادات ثم كل التوزيعات، مرتبة بالأسماء."""
        result: dict[str, dict[str, int]] = {}
        for name in sorted(self._counters):
            result[name] = {"counter": self._counters[name]}
        for name in sorted(self._distributions):
            result[name] = self._distributions[name].stats()
        return result

    def __len__(self) -> int:
        return len(self._counters) + len(self._distributions)


def render_metrics(registry: MetricsRegistry) -> str:
    """يرندر المقاييس عربيًا بشكل حتمي."""
    if not isinstance(registry, MetricsRegistry):
        raise MetricsError("registry_invalid", "المُرندَر يتطلب MetricsRegistry")
    snapshot = registry.snapshot()
    lines = ["المقاييس — مسجلة: " + str(len(snapshot))]
    for name, values in snapshot.items():
        if "counter" in values:
            lines.append("- " + name + ": عداد=" + str(values["counter"]))
        else:
            lines.append(
                "- " + name + ": عينات=" + str(values["count"])
                + " | أدنى=" + str(values["min"])
                + " | معدل=" + str(values["avg"])
                + " | أقصى=" + str(values["max"])
            )
    return "\n".join(lines)


__all__ = [
    "MetricsError",
    "MetricsRegistry",
    "render_metrics",
]
