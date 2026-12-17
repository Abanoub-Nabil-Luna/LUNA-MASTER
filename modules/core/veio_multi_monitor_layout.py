# -*- coding: utf-8 -*-
"""توزيع النوافذ على شاشات متعددة (S-ADJ) — توزيع حتمي منضبط.

الجلسات متعددة الشاشات تحتاج توزيعًا متوقعًا؛ هذا النموذج يوزع
نوافذ على شاشات بحسب أوزانها (مساحة الشاشة) ويتحقق من أن كل
نافذة تقع داخل حدود شاشتها — بلا ساعة ولا I/O.

العقد:
- الشاشة: معرف، عرض، ارتفاع، وزن (≥1) — الأبعاد بالبكسل الموجب.
- التوزيع: النوافذ تُسند بالترتيب للشاشات بالتناسب مع الأوزان
  (دورة عادلة على رزم داخلية بحجم سقف النسبة).
- كل نافذة تحصل على موضع (س، ص) داخل حدود شاشتها.
- إدخال تالف ⇒ خطأ صريح.
"""
from __future__ import annotations

from dataclasses import dataclass, field

__all__ = ["MultiMonitorLayout", "MonitorSpec", "WindowSpec", "Placement",
           "LayoutError", "MAX_MONITORS"]


MAX_MONITORS = 8


class LayoutError(ValueError):
    """توزيع شاشات تالف — رسائل عربية."""


@dataclass(frozen=True)
class MonitorSpec:
    """شاشة: معرف وأبعاد ووزن إسهام."""

    monitor_id: str
    width: int
    height: int
    weight: int

    def area(self) -> int:
        return self.width * self.height

    def contains(self, x: int, y: int, w: int, h: int) -> bool:
        return (x >= 0 and y >= 0 and w > 0 and h > 0
                and x + w <= self.width and y + h <= self.height)


@dataclass(frozen=True)
class WindowSpec:
    """نافذة: معرف وأبعاد مطلوبة."""

    window_id: str
    width: int
    height: int


@dataclass
class Placement:
    """نافذة مُسندة: موضعها وشاشتها."""

    window_id: str
    monitor_id: str
    x: int
    y: int

    def to_dict(self) -> "dict":
        return {"window_id": self.window_id, "monitor_id": self.monitor_id,
                "x": self.x, "y": self.y}


class MultiMonitorLayout:
    """موزع نوافذ على شاشات — حتمي بالكامل."""

    def __init__(self, monitors: "list") -> None:
        if not isinstance(monitors, (list, tuple)) or not monitors:
            raise LayoutError("قائمة شاشات فارغة")
        if len(monitors) > MAX_MONITORS:
            raise LayoutError(f"حد أقصى {MAX_MONITORS} شاشات")
        parsed: "list" = []
        seen_ids: "set" = set()
        for item in monitors:
            monitor = self._parse_monitor(item)
            if monitor.monitor_id in seen_ids:
                raise LayoutError(f"معرف شاشة مكرر: {monitor.monitor_id}")
            seen_ids.add(monitor.monitor_id)
            parsed.append(monitor)
        self._monitors = parsed

    @staticmethod
    def _parse_monitor(item: object) -> MonitorSpec:
        if isinstance(item, dict):
            monitor_id = item.get("monitor_id") or item.get("id")
            width, height = item.get("width"), item.get("height")
            weight = item.get("weight", 1)
        elif isinstance(item, (tuple, list)) and len(item) in (3, 4):
            monitor_id, width, height = item[0], item[1], item[2]
            weight = item[3] if len(item) == 4 else 1
        else:
            raise LayoutError(f"شاشة غير مفهومة: {item!r}")
        if not isinstance(monitor_id, str) or not monitor_id.strip():
            raise LayoutError("معرف الشاشة مطلوب")
        for name, value in (("عرض", width), ("ارتفاع", height)):
            if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
                raise LayoutError(f"{name} الشاشة عدد موجب: {value!r}")
        if not isinstance(weight, int) or isinstance(weight, bool) or weight < 1:
            raise LayoutError(f"الوزن عدد ≥1: {weight!r}")
        return MonitorSpec(monitor_id.strip(), width, height, weight)

    def distribute(self, windows: "list") -> "list":
        """يوزع النوافذ: رزم متناسبة مع الأوزان، مواضع شبكية داخلية."""
        if not isinstance(windows, (list, tuple)):
            raise LayoutError("النوافذ ليست قائمة")
        parsed = [self._parse_window(item) for item in windows]
        if not parsed:
            return []
        buckets = self._buckets(len(parsed))
        placements: "list" = []
        index = 0
        for monitor, count in zip(self._monitors, buckets):
            for _ in range(count):
                window = parsed[index]
                position = self._grid_position(monitor, window, index)
                if not monitor.contains(position[0], position[1], window.width, window.height):
                    raise LayoutError(f"نافذة {window.window_id} لا تتسع في {monitor.monitor_id}")
                placements.append(Placement(window.window_id, monitor.monitor_id,
                                            position[0], position[1]))
                index += 1
        return placements

    def _buckets(self, window_count: int) -> "list":
        """يحسب عدد نوافذ كل شاشة بحسب الأوزان — عادل وأكبر-بقية أولًا."""
        total_weight = sum(monitor.weight for monitor in self._monitors)
        raw = [window_count * monitor.weight / total_weight for monitor in self._monitors]
        floors = [int(value) for value in raw]
        remainder = window_count - sum(floors)
        order = sorted(range(len(raw)), key=lambda i: (-(raw[i] - floors[i]), i))
        for i in order[:remainder]:
            floors[i] += 1
        return floors

    @staticmethod
    def _grid_position(monitor: MonitorSpec, window: WindowSpec, index: int) -> "tuple":
        """موضع شبكي: عمودي متتالي مع هامش 8px ونقطة بداية آمنة."""
        margin = 8
        per_column = max(1, (monitor.height - margin) // (window.height + margin))
        column, row = divmod(index, per_column)
        x = margin + column * (window.width + margin)
        y = margin + row * (window.height + margin)
        return (min(x, max(0, monitor.width - window.width - margin)),
                min(y, max(0, monitor.height - window.height - margin)))

    @staticmethod
    def _parse_window(item: object) -> WindowSpec:
        if isinstance(item, dict):
            window_id, width, height = item.get("window_id"), item.get("width"), item.get("height")
        elif isinstance(item, (tuple, list)) and len(item) == 3:
            window_id, width, height = item
        else:
            raise LayoutError(f"نافذة غير مفهومة: {item!r}")
        if not isinstance(window_id, str) or not window_id.strip():
            raise LayoutError("معرف النافذة مطلوب")
        for name, value in (("عرض", width), ("ارتفاع", height)):
            if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
                raise LayoutError(f"{name} النافذة عدد موجب: {value!r}")
        return WindowSpec(window_id.strip(), width, height)

    def monitors(self) -> "list":
        return [{"monitor_id": m.monitor_id, "width": m.width,
                 "height": m.height, "weight": m.weight} for m in self._monitors]
