"""luna_lin_regression — انحدار خطي بسيط بالطريقة الأقل تربيعيًا.

ميل، تقاطع، تنبؤ، R²، وأخطاء. مكتبة قياسية فقط، بلا اعتماديات.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import math as _math


def fit(xs, ys):
    "يملأ نموذج y = slope*x + intercept؛ يرجع (slope, intercept)."
    n = len(xs)
    if n != len(ys) or n < 2:
        raise ValueError("need equal-length x and y with at least 2 points")
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    sxx = sum((x - mean_x) ** 2 for x in xs)
    if sxx == 0:
        raise ValueError("x values have zero variance")
    sxy = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    slope = sxy / sxx
    intercept = mean_y - slope * mean_x
    return slope, intercept


def predict(x, slope, intercept):
    "تنبؤ نقطة واحدة."
    return slope * x + intercept


def predict_all(xs, slope, intercept):
    "تنبؤ قائمة."
    return [predict(x, slope, intercept) for x in xs]


def residuals(xs, ys, slope, intercept):
    "البواقي الفعلية - المتوقعة."
    return [y - predict(x, slope, intercept) for x, y in zip(xs, ys)]


def r_squared(xs, ys, slope, intercept):
    "معامل التحديد R²."
    mean_y = sum(ys) / len(ys)
    ss_tot = sum((y - mean_y) ** 2 for y in ys)
    ss_res = sum(r ** 2 for r in residuals(xs, ys, slope, intercept))
    if ss_tot == 0:
        return 1.0 if ss_res == 0 else 0.0
    return 1 - ss_res / ss_tot


def pearson_r(xs, ys):
    "معامل ارتباط بيرسون."
    n = len(xs)
    if n != len(ys) or n < 2:
        raise ValueError("need equal-length data")
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    sxy = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    sxx = _math.sqrt(sum((x - mean_x) ** 2 for x in xs))
    syy = _math.sqrt(sum((y - mean_y) ** 2 for y in ys))
    if sxx == 0 or syy == 0:
        return 0.0
    return sxy / (sxx * syy)


def rmse(xs, ys, slope, intercept):
    "الجذر المتوسط لمربعات الخطأ."
    res = residuals(xs, ys, slope, intercept)
    return _math.sqrt(sum(r ** 2 for r in res) / len(res))


def mae(xs, ys, slope, intercept):
    "متوسط الخطأ المطلق."
    res = residuals(xs, ys, slope, intercept)
    return sum(abs(r) for r in res) / len(res)


def summary(xs, ys):
    "ملخص النموذج الكامل في قاموس."
    slope, intercept = fit(xs, ys)
    return {
        "slope": slope,
        "intercept": intercept,
        "r2": r_squared(xs, ys, slope, intercept),
        "r": pearson_r(xs, ys),
        "rmse": rmse(xs, ys, slope, intercept),
        "mae": mae(xs, ys, slope, intercept),
    }


def forecast_x_for_y(target_y, slope, intercept):
    "أي قيمة x ينتج y معينة (لميل غير صفري)."
    if slope == 0:
        raise ValueError("slope is zero; x is undetermined")
    return (target_y - intercept) / slope


__all__ = [
    "fit", "predict", "predict_all", "residuals", "r_squared",
    "pearson_r", "rmse", "mae", "summary", "forecast_x_for_y",
]
