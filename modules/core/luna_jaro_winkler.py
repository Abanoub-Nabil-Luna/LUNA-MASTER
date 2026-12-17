"""luna_jaro_winkler — تشابه جارو-وينكلر مع بادئة تعزيز للنصوص.

قيمة 0..1 مع إعدادات البادئة القياسية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def jaro(a, b):
    "تشابه جارو الأساسي 0..1."
    a, b = str(a or ""), str(b or "")
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    len_a, len_b = len(a), len(b)
    window = max(len_a, len_b) // 2 - 1
    if window < 0:
        window = 0
    flags_a = [False] * len_a
    flags_b = [False] * len_b
    matches = 0
    for i in range(len_a):
        low = max(0, i - window)
        high = min(i + window + 1, len_b)
        for j in range(low, high):
            if not flags_b[j] and a[i] == b[j]:
                flags_a[i] = True
                flags_b[j] = True
                matches += 1
                break
    if matches == 0:
        return 0.0
    half_transpositions = 0
    k = 0
    for i in range(len_a):
        if flags_a[i]:
            while not flags_b[k]:
                k += 1
            if a[i] != b[k]:
                half_transpositions += 1
            k += 1
    transpositions = half_transpositions / 2.0
    m = float(matches)
    return (m / len_a + m / len_b + (m - transpositions) / m) / 3.0


def jaro_winkler(a, b, prefix_scale=0.1, max_prefix=4):
    "جارو مع تعزيز البادئة المشتركة."
    base = jaro(a, b)
    a, b = str(a or ""), str(b or "")
    if base < 0.7 or prefix_scale <= 0:
        return base
    prefix = 0
    for x, y in zip(a[:max_prefix], b[:max_prefix]):
        if x == y:
            prefix += 1
        else:
            break
    boosted = base + prefix * prefix_scale * (1.0 - base)
    return min(1.0, boosted)


def similarity(a, b):
    "اسم بديل لجارو-وينكلر القياسي."
    return jaro_winkler(a, b)


def is_match(a, b, threshold=0.85):
    "قرار مطابقة بعتبة."
    return jaro_winkler(a, b) >= threshold


def best_candidate(query, candidates, threshold=0.0):
    "أفضل مرشح؛ يرجع (مرشح، درجة) أو (None, 0)."
    best = None
    best_score = -1.0
    for cand in candidates:
        score = jaro_winkler(query, str(cand or ""))
        if score > best_score:
            best_score = score
            best = cand
    if best is None or best_score < threshold:
        return None, 0.0
    return best, best_score


def dedupe_fuzzy(items, threshold=0.9):
    "يحذف العناصر المتشابهة جدًا مع حفظ الأول."
    kept = []
    for item in items:
        text = str(item or "")
        if all(jaro_winkler(text, str(k)) < threshold for k in kept):
            kept.append(item)
    return kept


__all__ = [
    "jaro", "jaro_winkler", "similarity", "is_match", "best_candidate",
    "dedupe_fuzzy",
]
