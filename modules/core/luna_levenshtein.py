"""luna_levenshtein — مسافة ليفنشتاين وعمليات تحرير مع تتبع المسار.

حساب DP كامل، مسافة محدودة بعتبة، واسترجاع العمليات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def distance(a, b):
    "مسافة ليفنشتاين بين نصين."
    a = str(a or "")
    b = str(b or "")
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        current = [i]
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            current.append(min(
                previous[j] + 1,
                current[j - 1] + 1,
                previous[j - 1] + cost,
            ))
        previous = current
    return previous[-1]


def distance_bounded(a, b, max_dist):
    "مسافة مع قطع مبكر عند عتبة؛ ترجع العتبة+1 عند التجاوز."
    max_dist = int(max_dist)
    if max_dist < 0:
        raise ValueError("max_dist must be >= 0")
    a = str(a or "")
    b = str(b or "")
    if abs(len(a) - len(b)) > max_dist:
        return max_dist + 1
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        current = [i]
        row_min = i
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            value = min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost)
            current.append(value)
            row_min = min(row_min, value)
        if row_min > max_dist:
            return max_dist + 1
        previous = current
    return previous[-1] if previous[-1] <= max_dist else max_dist + 1


def similarity(a, b):
    "تشابه 0..1 مقلوب المسافة."
    a = str(a or "")
    b = str(b or "")
    longest = max(len(a), len(b))
    if longest == 0:
        return 1.0
    return round(1.0 - distance(a, b) / longest, 4)


def operations(a, b):
    "قائمة عمليات التحويل: (نوع، من_فهرس، حرف/بديل)."
    a = str(a or "")
    b = str(b or "")
    m, n = len(a), len(b)
    table = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        table[i][0] = i
    for j in range(n + 1):
        table[0][j] = j
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            table[i][j] = min(
                table[i - 1][j] + 1,
                table[i][j - 1] + 1,
                table[i - 1][j - 1] + cost,
            )
    ops = []
    i, j = m, n
    while i > 0 or j > 0:
        if i > 0 and j > 0 and a[i - 1] == b[j - 1]:
            ops.append(("match", i - 1, a[i - 1]))
            i -= 1
            j -= 1
        elif i > 0 and j > 0 and table[i][j] == table[i - 1][j - 1] + 1:
            ops.append(("replace", i - 1, b[j - 1]))
            i -= 1
            j -= 1
        elif i > 0 and table[i][j] == table[i - 1][j] + 1:
            ops.append(("delete", i - 1, a[i - 1]))
            i -= 1
        else:
            ops.append(("insert", j - 1, b[j - 1]))
            j -= 1
    ops.reverse()
    return ops


def normalized_distance(a, b):
    "مسافة مطبعة 0..1."
    a = str(a or "")
    b = str(b or "")
    longest = max(len(a), len(b))
    if longest == 0:
        return 0.0
    return round(distance(a, b) / longest, 4)


def closest(target, candidates, limit=3):
    "أقرب النصوص للهدف."
    if limit < 1:
        raise ValueError("limit must be >= 1")
    scored = [(distance(target, c), c) for c in candidates]
    scored.sort(key=lambda p: (p[0], p[1]))
    return scored[:limit]


def damerau_levenshtein(a, b):
    "مسافة مع تبديل الجيران (OSA)."
    a = str(a or "")
    b = str(b or "")
    m, n = len(a), len(b)
    table = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        table[i][0] = i
    for j in range(n + 1):
        table[0][j] = j
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            table[i][j] = min(
                table[i - 1][j] + 1,
                table[i][j - 1] + 1,
                table[i - 1][j - 1] + cost,
            )
            if (i > 1 and j > 1 and a[i - 1] == b[j - 2]
                    and a[i - 2] == b[j - 1]):
                table[i][j] = min(table[i][j], table[i - 2][j - 2] + 1)
    return table[m][n]


__all__ = [
    "distance", "distance_bounded", "similarity", "operations",
    "normalized_distance", "closest", "damerau_levenshtein",
]
