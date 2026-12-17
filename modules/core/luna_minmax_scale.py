"""luna_minmax_scale — تطبيع وقياس قيم إلى نطاقات موحدة.

min-max، z-score، قياس بمتوسط، قص القيم، وقياس عمود مصفوفة.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def _check(values):
    if not values:
        raise ValueError("empty data")


def minmax(values, low=0.0, high=1.0):
    "قياس min-max إلى نطاق [low, high]."
    _check(values)
    if low >= high:
        raise ValueError("low must be < high")
    lo = min(values)
    hi = max(values)
    span = hi - lo
    target = high - low
    if span == 0:
        return [low + target / 2.0 for _ in values]
    return [low + (v - lo) / span * target for v in values]


def zscore(values):
    "قياس z (انحراف معياري 1)."
    _check(values)
    mu = sum(values) / len(values)
    var = sum((v - mu) ** 2 for v in values) / len(values)
    sigma = var ** 0.5
    if sigma == 0:
        return [0.0 for _ in values]
    return [(v - mu) / sigma for v in values]


def mean_scale(values):
    "قياس بالمتوسط: قيمة / متوسط المطلق."
    _check(values)
    mu = sum(values) / len(values)
    mean_abs = sum(abs(v) for v in values) / len(values)
    if mean_abs == 0:
        return [0.0 for _ in values]
    return [v / mean_abs for v in values]


def robust_scale(values):
    "قياس قوي بالوسيط والمدى الربيعي."
    _check(values)
    ordered = sorted(values)
    n = len(ordered)

    def q(p):
        pos = p * (n - 1)
        lo = int(pos)
        hi = min(lo + 1, n - 1)
        frac = pos - lo
        return ordered[lo] * (1 - frac) + ordered[hi] * frac

    med = q(0.5)
    spread = q(0.75) - q(0.25)
    if spread == 0:
        return [0.0 for _ in values]
    return [(v - med) / spread for v in values]


def clamp(values, low, high):
    "يقص القيم في نطاق."
    if low > high:
        raise ValueError("low must be <= high")
    return [max(low, min(high, v)) for v in values]


def scale_column(matrix, col, method="minmax"):
    "يقيس عمودًا واحدًا في مصفوفة ويرجع المصفوفة الجديدة."
    if not matrix:
        raise ValueError("empty matrix")
    if any(len(row) <= col for row in matrix):
        raise ValueError("row too short for column index")
    column_values = [row[col] for row in matrix]
    if method == "minmax":
        scaled = minmax(column_values)
    elif method == "zscore":
        scaled = zscore(column_values)
    elif method == "robust":
        scaled = robust_scale(column_values)
    else:
        raise ValueError("unknown method: " + method)
    return [list(row[:col]) + [s] + list(row[col + 1:]) for row, s in zip(matrix, scaled)]


def unit_vector(values):
    "متجه وحدة (طول 1)؛ المتجه الصفري يبقى صفريًا."
    _check(values)
    norm = (sum(v * v for v in values)) ** 0.5
    if norm == 0:
        return [0.0 for _ in values]
    return [v / norm for v in values]


def inverse_minmax(scaled, original_low, original_high, low=0.0, high=1.0):
    "يعكس قياس min-max إلى النطاق الأصلي."
    if high == low:
        raise ValueError("scaled range must be non-degenerate")
    span = original_high - original_low
    return [original_low + (s - low) / (high - low) * span for s in scaled]


__all__ = [
    "minmax", "zscore", "mean_scale", "robust_scale", "clamp",
    "scale_column", "unit_vector", "inverse_minmax",
]
