"""luna_correlation — ارتباط بيرسون وسبيرمان مع مصفوفة وتفسير.

بيانات كاملية، رتب، مصفوفة ارتباط لعدة متغيرات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import math as _math


def _check_pairs(xs, ys):
    if len(xs) != len(ys) or len(xs) < 2:
        raise ValueError("need equal-length lists with at least 2 points")


def pearson(xs, ys):
    "ارتباط بيرسون الخطي في [-1,1]."
    _check_pairs(xs, ys)
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sx = _math.sqrt(sum((x - mx) ** 2 for x in xs))
    sy = _math.sqrt(sum((y - my) ** 2 for y in ys))
    if sx == 0 or sy == 0:
        return 0.0
    return max(-1.0, min(1.0, cov / (sx * sy)))


def _ranks(values):
    "رتب متوسطة للتعادلات."
    ordered = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(ordered):
        j = i
        while j + 1 < len(ordered) and values[ordered[j + 1]] == values[ordered[i]]:
            j += 1
        avg_rank = (i + j) / 2.0 + 1
        for k in range(i, j + 1):
            ranks[ordered[k]] = avg_rank
        i = j + 1
    return ranks


def spearman(xs, ys):
    "ارتباط سبيرمان (بيرسون على الرتب)."
    _check_pairs(xs, ys)
    return pearson(_ranks(xs), _ranks(ys))


def kendall_tau(xs, ys):
    "تو كندال (مطابقة/عدم مطابقة الأزواج)."
    _check_pairs(xs, ys)
    n = len(xs)
    concordant = 0
    discordant = 0
    for i in range(n - 1):
        for j in range(i + 1, n):
            dx = xs[i] - xs[j]
            dy = ys[i] - ys[j]
            sign = dx * dy
            if sign > 0:
                concordant += 1
            elif sign < 0:
                discordant += 1
    denom = n * (n - 1) / 2.0
    if denom == 0:
        return 0.0
    return (concordant - discordant) / denom


def interpret(r):
    "تفسير تقريبي لقوة الارتباط."
    r = abs(r)
    if r >= 0.9:
        return "very strong"
    if r >= 0.7:
        return "strong"
    if r >= 0.5:
        return "moderate"
    if r >= 0.3:
        return "weak"
    return "negligible"


def correlation_matrix(columns):
    "مصفوفة ارتباط لقائمة أعمدة متساوية الطول."
    if not columns:
        raise ValueError("no columns")
    n = len(columns[0])
    for col in columns:
        if len(col) != n:
            raise ValueError("columns must have equal length")
    size = len(columns)
    matrix = []
    for i in range(size):
        row = []
        for j in range(size):
            if i == j:
                row.append(1.0)
            else:
                row.append(pearson(columns[i], columns[j]))
        matrix.append(row)
    return matrix


def strongest_pair(columns, names=None):
    "أقوى زوج ارتباط (بالمطلق) مع أسماء اختيارية."
    matrix = correlation_matrix(columns)
    best = None
    for i in range(len(columns)):
        for j in range(i + 1, len(columns)):
            score = abs(matrix[i][j])
            if best is None or score > best[0]:
                label_a = names[i] if names else str(i)
                label_b = names[j] if names else str(j)
                best = (score, label_a, label_b, matrix[i][j])
    if best is None:
        raise ValueError("need at least 2 columns")
    return {"abs": best[0], "a": best[1], "b": best[2], "r": best[3]}


__all__ = [
    "pearson", "spearman", "kendall_tau", "interpret",
    "correlation_matrix", "strongest_pair",
]
