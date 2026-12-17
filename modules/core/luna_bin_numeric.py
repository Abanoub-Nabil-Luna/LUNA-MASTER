"""luna_bin_numeric — تقسيم قيم إلى صناديق.

صناديق متساوية وتسميات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def bin_index(value, low, high, bins):
        "فهرس الصندوق لقيمة."
        value = float(value)
        low = float(low)
        high = float(high)
        bins = int(bins)
        if bins <= 0:
                raise ValueError("bins must be positive")
        if high <= low:
                raise ValueError("high must exceed low")
        if value < low or value > high:
                raise ValueError("value out of range")
        if value == high:
                return bins - 1
        return int((value - low) / (high - low) * bins)


def bin_edges(low, high, bins):
        "حدود الصناديق."
        low = float(low)
        high = float(high)
        bins = int(bins)
        if bins <= 0 or high <= low:
                raise ValueError("bad range or bins")
        step = (high - low) / bins
        return [round(low + step * i, 10) for i in range(bins + 1)]


def bin_values(values, low, high, bins):
        "يوزع القيم على صناديق."
        counts = [0] * int(bins)
        for value in values:
                counts[bin_index(value, low, high, bins)] += 1
        return counts


def labeled_bins(values, labels, low, high):
        "يشعل القيم بتسميات الصناديق."
        bins = len(labels)
        if bins == 0:
                raise ValueError("no labels")
        return [labels[bin_index(v, low, high, bins)] for v in values]


def histogram_text(values, low, high, bins, mark="#"):
        "مدرج تكراري نصي."
        counts = bin_values(values, low, high, bins)
        edges = bin_edges(low, high, bins)
        lines = []
        for index, count in enumerate(counts):
                lines.append(str(edges[index]) + ": " + mark * count)
        return "\n".join(lines)


def quantile_bins(values, bins):
        "صناديق بربعيات البيانات نفسها."
        values = sorted(float(v) for v in values)
        bins = int(bins)
        if bins <= 0 or len(values) < bins:
                raise ValueError("not enough values")
        out = []
        size = len(values) // bins
        for index in range(bins):
                start = index * size
                end = start + size if index < bins - 1 else len(values)
                out.append((values[start], values[end - 1]))
        return out


__all__ = [
        "bin_index", "bin_edges", "bin_values", "labeled_bins",
        "histogram_text", "quantile_bins",
]
