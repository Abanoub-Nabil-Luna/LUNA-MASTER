"""luna_fuzzy_ratio — مقارنات تقريبية: نسبة LCS، Partial، Token، وأفضل مطابقة.

تكميل لـ edit_distance الموجود بنسب مئوية جاهزة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def _lcs_length(a, b):
    if not a or not b:
        return 0
    prev = [0] * (len(b) + 1)
    for i in range(1, len(a) + 1):
        curr = [0] * (len(b) + 1)
        ca = a[i - 1]
        for j in range(1, len(b) + 1):
            if ca == b[j - 1]:
                curr[j] = prev[j - 1] + 1
            else:
                curr[j] = curr[j - 1] if curr[j - 1] >= prev[j] else prev[j]
        prev = curr
    return prev[-1]


def ratio(a, b):
    "نسبة تشابه LCS مئوية 0..100."
    a, b = str(a or ""), str(b or "")
    if not a and not b:
        return 100.0
    if not a or not b:
        return 0.0
    lcs = _lcs_length(a, b)
    return 200.0 * lcs / (len(a) + len(b))


def partial_ratio(a, b):
    "أفضل نسبة لقطع قصير داخل النص الأطول."
    a, b = str(a or ""), str(b or "")
    if not a or not b:
        return 0.0
    if len(a) > len(b):
        a, b = b, a
    best = 0.0
    span = len(a)
    for i in range(len(b) - span + 1):
        window = b[i:i + span]
        score = ratio(a, window)
        if score > best:
            best = score
        if best >= 100.0:
            break
    return best


def token_set_ratio(a, b):
    "نسبة على مجموعة الكلمات (ترتيب حر)."
    ta = set(str(a or "").split())
    tb = set(str(b or "").split())
    if not ta and not tb:
        return 100.0
    if not ta or not tb:
        return 0.0
    matched = 0
    total = 0
    while ta:
        word = ta.pop()
        total += len(word)
        if word in tb:
            tb.discard(word)
            matched += len(word)
    total += sum(len(w) for w in tb)
    if total == 0:
        return 0.0
    return 200.0 * matched / total


def token_sort_ratio(a, b):
    "نسبة بعد ترتيب كلمات كل نص."
    sa = " ".join(sorted(str(a or "").split()))
    sb = " ".join(sorted(str(b or "").split()))
    return ratio(sa, sb)


def best_match(query, choices, min_score=0.0):
    "أفضل اختيار من قائمة نصوص؛ يرجع (نص، نسبة)."
    query = str(query or "")
    best = None
    best_score = -1.0
    for choice in choices:
        score = ratio(query, str(choice or ""))
        if score > best_score:
            best_score = score
            best = choice
    if best is None or best_score < min_score:
        return None, 0.0
    return best, best_score


def top_matches(query, choices, limit=3):
    "أعلى limit مطابقة مرتبة تنازليًا."
    scored = [(str(c), ratio(str(query or ""), str(c))) for c in choices]
    scored.sort(key=lambda pair: (-pair[1], pair[0]))
    return scored[:max(0, int(limit))]


def is_similar(a, b, threshold=80.0):
    "قرار ثنائي بعتبة."
    return ratio(a, b) >= threshold


def hamming_ratio(a, b):
    "نسبة مبنية على مسافة هامينغ للنصوص المتساوية الطول (وإلا 0)."
    a, b = str(a or ""), str(b or "")
    if len(a) != len(b) or not a:
        return 0.0
    same = sum(1 for x, y in zip(a, b) if x == y)
    return 100.0 * same / len(a)


def starts_with_ratio(prefix, text):
    "نسبة مطابقة بادئة."
    prefix, text = str(prefix or ""), str(text or "")
    if not prefix:
        return 0.0
    if len(prefix) > len(text):
        return 0.0
    same = sum(1 for x, y in zip(prefix, text[:len(prefix)]) if x == y)
    return 100.0 * same / len(prefix)


__all__ = [
    "ratio", "partial_ratio", "token_set_ratio", "token_sort_ratio",
    "best_match", "top_matches", "is_similar", "hamming_ratio",
    "starts_with_ratio",
]
