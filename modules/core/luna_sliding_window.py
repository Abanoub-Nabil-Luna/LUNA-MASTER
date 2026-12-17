"""luna_sliding_window — إحصاءات نوافذ منزلقة ومتوسطات متحركة.

نوافذ بأحجام خطوة مرنة مع دوال تجميع مخصصة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def windows(data, size, step=1, pad=False):
    "قوائم نوافذ منزلقة."
    size = int(size)
    step = int(step)
    if size <= 0 or step <= 0:
        raise ValueError("size and step must be positive")
    data = list(data)
    if pad and len(data) < size:
        out = [data + [None] * (size - len(data))]
        return out
    out = []
    i = 0
    while i + size <= len(data):
        out.append(data[i:i + size])
        i += step
    if pad and len(data) >= size and (len(data) - size) % step != 0:
        tail = data[-size:]
        if not out or out[-1] != tail:
            out.append(tail)
    return out


def sliding_sums(data, size, step=1):
    "مجموع كل نافذة."
    return [sum(w) for w in windows(data, size, step)]


def sliding_max(data, size, step=1):
    "أقصى كل نافذة."
    return [max(w) for w in windows(data, size, step)]


def sliding_min(data, size, step=1):
    "أدنى كل نافذة."
    return [min(w) for w in windows(data, size, step)]


def sliding_mean(data, size, step=1, ndigits=2):
    "متوسط كل نافذة."
    out = []
    for w in windows(data, size, step):
        out.append(round(sum(w) / len(w), ndigits))
    return out


def rolling_apply(data, size, func, step=1):
    "يطبّق دالة على كل نافذة."
    return [func(w) for w in windows(data, size, step)]


def expanding_max(data):
    "القيمة القصوى التراكمية."
    out = []
    best = None
    for x in data:
        best = x if best is None or x > best else best
        out.append(best)
    return out


def diffs(data):
    "الفروق المتتالية."
    data = list(data)
    return [data[i + 1] - data[i] for i in range(len(data) - 1)]


def pct_changes(data, ndigits=2):
    "نسب التغير المئوية بين المتتاليات."
    data = [float(x) for x in data]
    out = []
    for i in range(len(data) - 1):
        prev = data[i]
        if prev == 0:
            out.append(None)
        else:
            out.append(round((data[i + 1] - prev) / abs(prev) * 100, ndigits))
    return out


def moving_volatility(data, size, ndigits=2):
    "الانحراف المعياري لكل نافذة."
    out = []
    for w in windows(data, size):
        mean = sum(w) / len(w)
        var = sum((x - mean) ** 2 for x in w) / len(w)
        out.append(round(var ** 0.5, ndigits))
    return out


def lag_features(data, lags=1):
    "ميزات تأخير: قائمة صفوف (الحالي، السابق...)."
    lags = int(lags)
    if lags < 1:
        raise ValueError("lags must be >= 1")
    data = list(data)
    out = []
    for i in range(lags, len(data)):
        row = [data[i]] + [data[i - k] for k in range(1, lags + 1)]
        out.append(row)
    return out


__all__ = [
    "windows", "sliding_sums", "sliding_max", "sliding_min",
    "sliding_mean", "rolling_apply", "expanding_max", "diffs",
    "pct_changes", "moving_volatility", "lag_features",
]
