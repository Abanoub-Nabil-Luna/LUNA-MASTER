"""luna_zscore — درجات z القياسية والمتتابعة والمعدلة بـ MAD للسلاسل.

ز نقطة، ز متحرك بنافذة، وز MAD القوي ضد الشواذ. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def _stats(values):
    n = len(values)
    mu = sum(values) / n
    var = sum((v - mu) ** 2 for v in values) / n
    return mu, var ** 0.5


def z_of(value, mean, sigma):
    "z لنقطة واحدة بمتوسط وانحراف معينين."
    if sigma == 0:
        raise ValueError("sigma must not be zero")
    return (value - mean) / sigma


def z_scores(values):
    "درجات z لعينة كاملة."
    if len(values) < 2:
        raise ValueError("need at least 2 values")
    mu, sigma = _stats(values)
    if sigma == 0:
        return [0.0 for _ in values]
    return [(v - mu) / sigma for v in values]


def rolling_z(values, window):
    "z متحرك: كل نقطة مقابل النافذة السابقة لها."
    if window < 2:
        raise ValueError("window must be >= 2")
    out = []
    for i in range(len(values)):
        start = max(0, i - window)
        history = values[start:i]
        if len(history) < 2:
            out.append(0.0)
            continue
        mu = sum(history) / len(history)
        var = sum((h - mu) ** 2 for h in history) / len(history)
        sigma = var ** 0.5
        if sigma == 0:
            out.append(0.0)
        else:
            out.append((values[i] - mu) / sigma)
    return out


def _median(sorted_values):
    n = len(sorted_values)
    mid = n // 2
    if n % 2:
        return sorted_values[mid]
    return (sorted_values[mid - 1] + sorted_values[mid]) / 2.0


def modified_z(values):
    "z معدل بـ MAD (متوسط الانحراف المطلق) — أقوى ضد الشواذ."
    if len(values) < 2:
        raise ValueError("need at least 2 values")
    med = _median(sorted(values))
    mad = _median(sorted(abs(v - med) for v in values))
    if mad == 0:
        return [0.0 for _ in values]
    return [0.6745 * (v - med) / mad for v in values]


def is_outlier_z(value, values, threshold=3.0):
    "هل قيمة شاذة بعتبة z؟"
    if len(values) < 2:
        return False
    mu, sigma = _stats(values)
    if sigma == 0:
        return False
    return abs((value - mu) / sigma) > threshold


def is_outlier_modified(value, values, threshold=3.5):
    "شواذ بمعيار z المعدل."
    if len(values) < 2:
        return False
    zs = modified_z(values + [value])
    return abs(zs[-1]) > threshold


def pct_from_mean(value, values):
    "بعد القيمة عن المتوسط كنسبة من الانحراف (نفس z لكن 0..مئوية اختيارية)."
    mu, sigma = _stats(values)
    if sigma == 0:
        return 0.0
    return (value - mu) / sigma


def normalize_pair(a, b):
    "يحول زوج قيم إلى (z أ، z ب) مقابل متوسطهما المشترك."
    mu = (a + b) / 2.0
    sigma = abs(a - b) / 2.0
    if sigma == 0:
        return 0.0, 0.0
    return (a - mu) / sigma, (b - mu) / sigma


__all__ = [
    "z_of", "z_scores", "rolling_z", "modified_z", "is_outlier_z",
    "is_outlier_modified", "pct_from_mean", "normalize_pair",
]
