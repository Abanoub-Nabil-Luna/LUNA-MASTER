"""luna_percent_change — تغيرات ونسب مئوية.

فرق وتغير وترتيب. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def percent_of(value, total):
        "نسبة قيمة من إجمالي (0..100)."
        total = float(total)
        if total == 0:
                raise ValueError("total cannot be zero")
        return round(float(value) / total * 100.0, 4)


def percent_change(old, new):
        "نسبة التغير من قيمة لقيمة."
        old = float(old)
        if old == 0:
                raise ValueError("old value cannot be zero")
        return round((float(new) - old) / abs(old) * 100.0, 4)


def change_direction(old, new, tolerance=0.0):
        "اتجاه التغير: up/down/flat."
        diff = float(new) - float(old)
        if abs(diff) <= float(tolerance):
                return "flat"
        return "up" if diff > 0 else "down"


def apply_percent(value, pct):
        "يضيف نسبة مئوية لقيمة."
        return float(value) * (1.0 + float(pct) / 100.0)


def reverse_percent(value, pct):
        "يستخرج القيمة الأصلية بعد تطبيق نسبة."
        factor = 1.0 + float(pct) / 100.0
        if factor == 0:
                raise ValueError("percent leads to zero factor")
        return float(value) / factor


def percent_difference(a, b):
        "الفرق النسبي بالنسبة للمتوسط."
        a = float(a)
        b = float(b)
        average = (a + b) / 2.0
        if average == 0:
                raise ValueError("average cannot be zero")
        return round(abs(a - b) / abs(average) * 100.0, 4)


def series_changes(values):
        "نسب تغير متتالية."
        out = []
        for index in range(1, len(values)):
                if values[index - 1] == 0:
                        out.append(None)
                else:
                        out.append(percent_change(values[index - 1], values[index]))
        return out


def cumulative_growth(values):
        "نمو تراكمي من أول قيمة."
        if not values or values[0] == 0:
                raise ValueError("series must start with non-zero")
        return [percent_change(values[0], v) for v in values]


__all__ = [
        "percent_of", "percent_change", "change_direction",
        "apply_percent", "reverse_percent", "percent_difference",
        "series_changes", "cumulative_growth",
]
