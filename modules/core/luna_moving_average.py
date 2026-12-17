"""luna_moving_average — متوسطات متحركة وتنعيم أسي للسلاسل الزمنية.

SMA، WMA، EMA، وتنبؤ بسيط بخطوة واحدة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def sma(values, window):
    "المتوسط المتحرك البسيط؛ يرجع قائمة بطول أصغر من المدخل."
    if window <= 0:
        raise ValueError("window must be positive")
    if len(values) < window:
        return []
    out = []
    running = sum(values[:window])
    out.append(running / window)
    for i in range(window, len(values)):
        running += values[i] - values[i - window]
        out.append(running / window)
    return out


def wma(values, window):
    "المتوسط المتحرك الموزون خطيًا (الأثقال 1..window)."
    if window <= 0:
        raise ValueError("window must be positive")
    if len(values) < window:
        return []
    weights = list(range(1, window + 1))
    denom = sum(weights)
    out = []
    for i in range(window - 1, len(values)):
        chunk = values[i - window + 1:i + 1]
        out.append(sum(w * v for w, v in zip(weights, chunk)) / denom)
    return out


def ema(values, alpha):
    "التنعيم الأسي؛ alpha في (0,1]. يرجع نفس طول المدخل."
    if not 0 < alpha <= 1:
        raise ValueError("alpha must be in (0,1]")
    if not values:
        return []
    out = [values[0]]
    for v in values[1:]:
        prev = out[-1]
        out.append(alpha * v + (1 - alpha) * prev)
    return out


def ema_span(values, span):
    "تنعيم أسي بمعامل مشتق من نافذة مكافئة (span)."
    if span < 1:
        raise ValueError("span must be >= 1")
    alpha = 2.0 / (span + 1.0)
    return ema(values, alpha)


def rolling_max(values, window):
    "أقصى نافذة متحركة."
    if window <= 0 or len(values) < window:
        return []
    return [max(values[i:i + window]) for i in range(len(values) - window + 1)]


def rolling_min(values, window):
    "أدنى نافذة متحركة."
    if window <= 0 or len(values) < window:
        return []
    return [min(values[i:i + window]) for i in range(len(values) - window + 1)]


def differences(values, lag=1):
    "الفروق المتتالية ببطء lag."
    if lag <= 0:
        raise ValueError("lag must be positive")
    if len(values) <= lag:
        return []
    return [values[i] - values[i - lag] for i in range(lag, len(values))]


def forecast_next_sma(values, window):
    "تنبؤ بخطوة واحدة بآخر متوسط بسيط."
    averages = sma(values, window)
    if not averages:
        raise ValueError("not enough data for window")
    return averages[-1]


def detect_trend(values, window=3, epsilon=1e-9):
    "يصنف اتجاه آخر نافذة: up/down/flat."
    tail = values[-window:] if len(values) >= window else values[:]
    if len(tail) < 2:
        return "flat"
    diffs = differences(tail)
    if all(d > epsilon for d in diffs):
        return "up"
    if all(d < -epsilon for d in diffs):
        return "down"
    return "flat"


__all__ = [
    "sma", "wma", "ema", "ema_span", "rolling_max", "rolling_min",
    "differences", "forecast_next_sma", "detect_trend",
]
