"""Pure-python distribution, correlation and group-comparison analytics (system #16).

Covers the computation half of the audit gap for system 16 (data_science):
"رسوم/توزيعات ارتباطات ومقارنات مجموعات، وربط استيراد ملفات المستخدم بواجهة
مرئية" — هذا الموديول هو طبقة الحساب الصرفة؛ الربط البصري يبقى لطبقة الواجهة.

Design:
- dependency-free (no numpy/scipy): honest descriptive statistics only;
- bounded inputs with explicit rejection of None/NaN/non-numeric/bool values;
- histogram with explicit bin edges and IQR-based outlier fences;
- Pearson and Spearman correlations, plus Welch t statistic and Cohen's d for
  two groups — no p-values here (لا قيم احتمالية بدون مكتبة إحصاء متخصصة،
  ويُذكر ذلك صراحة في النتائج بدل ادعاء استدلال كامل).
"""

import math
from typing import Any, Sequence

_MAX_POINTS = 100_000
_MAX_BINS = 200


def clean_numeric(values: Sequence[Any], *, max_points: int = _MAX_POINTS) -> list[float]:
    """يرشّح قائمة إلى أعداد صالحة فقط — يرفض bool وNaN واللانهاية وغير الأرقام."""
    if len(values) > max_points:
        raise ValueError("too_many_points")
    cleaned: list[float] = []
    for value in values:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("non_numeric_value")
        number = float(value)
        if math.isnan(number) or math.isinf(number):
            raise ValueError("non_finite_value")
        cleaned.append(number)
    return cleaned


def percentile(values: Sequence[float], p: float) -> float | None:
    """مئين باستقراء خطي — None لقائمة فارغة، ورفض للنطاق الخاطئ."""
    if not values:
        return None
    if not 0.0 <= p <= 100.0:
        raise ValueError("p_out_of_range")
    ordered = sorted(values)
    if len(ordered) == 1:
        return float(ordered[0])
    rank = (len(ordered) - 1) * (p / 100.0)
    low = int(rank)
    high = min(low + 1, len(ordered) - 1)
    fraction = rank - low
    return float(ordered[low]) * (1.0 - fraction) + float(ordered[high]) * fraction


def _mean(values: Sequence[float]) -> float:
    return sum(values) / len(values)


def _sample_stdev(values: Sequence[float]) -> float | None:
    if len(values) < 2:
        return None
    mean = _mean(values)
    variance = sum((v - mean) ** 2 for v in values) / (len(values) - 1)
    return math.sqrt(variance)


def describe(values: Sequence[Any]) -> dict[str, Any]:
    """إحصاء وصفي صادق: n ومتوسط ووسيط وانحراف وأرباع ومدى ربيعي."""
    data = clean_numeric(values)
    if not data:
        return {"n": 0}
    q1 = percentile(data, 25.0)
    q3 = percentile(data, 75.0)
    return {
        "n": len(data),
        "mean": round(_mean(data), 6),
        "median": percentile(data, 50.0),
        "stdev": round(_sample_stdev(data), 6) if len(data) >= 2 else None,
        "min": min(data),
        "max": max(data),
        "q1": round(q1, 6) if q1 is not None else None,
        "q3": round(q3, 6) if q3 is not None else None,
        "iqr": round((q3 or 0.0) - (q1 or 0.0), 6),
    }


def iqr_outliers(values: Sequence[Any]) -> dict[str, Any]:
    """قيم شاذة بأسوار IQR القياسية (1.5) — قائمتا الانخفاض والارتفاع وأسوارهما."""
    data = clean_numeric(values)
    if len(data) < 4:
        return {"low": [], "high": [], "fences": None, "note": "need_at_least_4_points"}
    q1 = percentile(data, 25.0) or 0.0
    q3 = percentile(data, 75.0) or 0.0
    iqr = q3 - q1
    low_fence = q1 - 1.5 * iqr
    high_fence = q3 + 1.5 * iqr
    return {
        "low": [v for v in data if v < low_fence],
        "high": [v for v in data if v > high_fence],
        "fences": {"low": round(low_fence, 6), "high": round(high_fence, 6)},
        "note": "ok",
    }


def histogram(values: Sequence[Any], bins: int = 10) -> dict[str, Any]:
    """مدرّج تكراري بحواف صريحة — الحاوية الأخيرة مغلقة لتشمل القيمة العليا."""
    if not isinstance(bins, int) or isinstance(bins, bool) or not 1 <= bins <= _MAX_BINS:
        raise ValueError("bins_out_of_range")
    data = clean_numeric(values)
    if not data:
        return {"edges": [], "counts": [], "n": 0}
    low = min(data)
    high = max(data)
    if low == high:
        return {"edges": [low, high], "counts": [len(data)], "n": len(data)}
    width = (high - low) / bins
    edges = [round(low + width * i, 9) for i in range(bins + 1)]
    counts = [0] * bins
    for value in data:
        index = int((value - low) / width)
        if index >= bins:
            index = bins - 1
        counts[index] += 1
    return {"edges": edges, "counts": counts, "n": len(data)}


def _pearson_from(xs: Sequence[float], ys: Sequence[float]) -> float | None:
    if len(xs) != len(ys) or len(xs) < 2:
        return None
    mean_x = _mean(xs)
    mean_y = _mean(ys)
    dx = [x - mean_x for x in xs]
    dy = [y - mean_y for y in ys]
    sum_dx2 = sum(v * v for v in dx)
    sum_dy2 = sum(v * v for v in dy)
    if sum_dx2 == 0.0 or sum_dy2 == 0.0:
        return None
    numerator = sum(a * b for a, b in zip(dx, dy))
    return numerator / math.sqrt(sum_dx2 * sum_dy2)


def pearson(xs: Sequence[Any], ys: Sequence[Any]) -> float | None:
    """ارتباط بيرسون — يرفض أطوالًا غير متساوية ويعيد None عند تباين صفري."""
    if len(xs) != len(ys):
        raise ValueError("length_mismatch")
    return _pearson_from(clean_numeric(xs), clean_numeric(ys))


def _ranks(values: Sequence[float]) -> list[float]:
    """رتب بمتوسط التعادل — نفس دلالات الترتيب القياسية."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    index = 0
    while index < len(order):
        end = index
        while end + 1 < len(order) and values[order[end + 1]] == values[order[index]]:
            end += 1
        average_rank = (index + end) / 2.0 + 1.0
        for position in range(index, end + 1):
            ranks[order[position]] = average_rank
        index = end + 1
    return ranks


def spearman(xs: Sequence[Any], ys: Sequence[Any]) -> float | None:
    """ارتباط سبيرمان: بيرسون على الرتب مع متوسط التعادل."""
    if len(xs) != len(ys):
        raise ValueError("length_mismatch")
    return _pearson_from(_ranks(clean_numeric(xs)), _ranks(clean_numeric(ys)))


def compare_groups(group_a: Sequence[Any], group_b: Sequence[Any]) -> dict[str, Any]:
    """مقارنة مجموعتين: فرق متوسطين وt ويلش وd كوهين — بلا قيم p (بدون scipy)."""
    a = clean_numeric(group_a)
    b = clean_numeric(group_b)
    n1, n2 = len(a), len(b)
    if n1 < 1 or n2 < 1:
        raise ValueError("empty_group")
    mean_a = _mean(a)
    mean_b = _mean(b)
    sd_a = _sample_stdev(a)
    sd_b = _sample_stdev(b)

    result: dict[str, Any] = {
        "n_a": n1,
        "n_b": n2,
        "mean_a": round(mean_a, 6),
        "mean_b": round(mean_b, 6),
        "diff": round(mean_a - mean_b, 6),
        "stdev_a": round(sd_a, 6) if sd_a is not None else None,
        "stdev_b": round(sd_b, 6) if sd_b is not None else None,
    }

    welch_t = None
    if sd_a is not None and sd_b is not None:
        denominator = math.sqrt(sd_a * sd_a / n1 + sd_b * sd_b / n2)
        if denominator > 0.0:
            welch_t = (mean_a - mean_b) / denominator
    result["welch_t"] = round(welch_t, 6) if welch_t is not None else None

    cohens_d = None
    if sd_a is not None and sd_b is not None and n1 + n2 > 2:
        pooled = math.sqrt(((n1 - 1) * sd_a * sd_a + (n2 - 1) * sd_b * sd_b) / (n1 + n2 - 2))
        if pooled > 0.0:
            cohens_d = (mean_a - mean_b) / pooled
    result["cohens_d"] = round(cohens_d, 6) if cohens_d is not None else None

    result["note"] = "descriptive_only_no_p_values_without_scipy"
    return result


__all__ = [
    "clean_numeric",
    "percentile",
    "describe",
    "iqr_outliers",
    "histogram",
    "pearson",
    "spearman",
    "compare_groups",
]

