"""luna_histogram — بناء مدرجات تكرارية بحدود صناديق صريحة أو عدد صناديق.

عدّ، نطاقات، كثافة، ورندر نصي. مكتبة قياسية فقط، بلا اعتماديات.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def auto_bounds(values, bins=10):
    "حدود صناديق متساوية من الأدنى للأعلى."
    if bins <= 0:
        raise ValueError("bins must be positive")
    if not values:
        raise ValueError("empty data")
    low = float(min(values))
    high = float(max(values))
    if low == high:
        low -= 0.5
        high += 0.5
    width = (high - low) / bins
    return [low + i * width for i in range(bins + 1)]


def _bin_index(value, bounds):
    "فهرس الصندوق لقيمة؛ القيم خارج النطاق ترجع None."
    if value < bounds[0] or value > bounds[-1]:
        return None
    n_bins = len(bounds) - 1
    for i in range(n_bins):
        if i == n_bins - 1:
            if bounds[i] <= value <= bounds[i + 1]:
                return i
        elif bounds[i] <= value < bounds[i + 1]:
            return i
    return None


def histogram(values, bounds):
    "يعدّ القيم داخل حدود؛ يرجع قائمة عدادات بطول (الحدود-1)."
    if len(bounds) < 2:
        raise ValueError("bounds need at least 2 edges")
    if any(bounds[i] > bounds[i + 1] for i in range(len(bounds) - 1)):
        raise ValueError("bounds must be ascending")
    counts = [0] * (len(bounds) - 1)
    for v in values:
        idx = _bin_index(float(v), bounds)
        if idx is not None:
            counts[idx] += 1
    return counts


def build(values, bins=10, bounds=None):
    "مدرج كامل: حدود وعدادات."
    if bounds is None:
        bounds = auto_bounds(values, bins)
    counts = histogram(values, bounds)
    return {"bounds": bounds, "counts": counts}


def ranges(bounds):
    "أزواج (بداية، نهاية) لكل صندوق."
    return [(bounds[i], bounds[i + 1]) for i in range(len(bounds) - 1)]


def total_count(result):
    "مجموع العدادات."
    return sum(result["counts"])


def density(result):
    "نسخ النسب التكرارية 0..1."
    total = total_count(result)
    if total == 0:
        return [0.0] * len(result["counts"])
    return [c / total for c in result["counts"]]


def mode_bin(result):
    "فهرس الصندوق الأكثر تكرارًا."
    counts = result["counts"]
    if not counts or max(counts) == 0:
        return -1
    return counts.index(max(counts))


def render_ascii(result, height=10, bar="#"):
    "رندر نصي عمودي للمدرج."
    counts = result["counts"]
    if not counts:
        return ""
    peak = max(counts)
    if peak == 0:
        peak = 1
    lines = []
    for level in range(height, 0, -1):
        row = ""
        for c in counts:
            scaled = round(c * height / peak)
            row += bar + " " if scaled >= level else "  "
        lines.append(row.rstrip())
    labels = " ".join(str(i) for i in range(len(counts)))
    lines.append(labels)
    return "\n".join(lines)


def cumulative(result):
    "عدادات تراكمية."
    out = []
    running = 0
    for c in result["counts"]:
        running += c
        out.append(running)
    return out


__all__ = [
    "auto_bounds", "histogram", "build", "ranges", "total_count",
    "density", "mode_bin", "render_ascii", "cumulative",
]
