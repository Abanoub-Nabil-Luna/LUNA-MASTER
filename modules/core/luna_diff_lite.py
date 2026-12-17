"""luna_diff_lite — فروق أسطر بخوارزمية LCS وتقرير موحد.

مقارنة قوائم أسطر مع سياق. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def lcs_table(a, b):
    "جدول LCS بين قائمتي أسطر."
    m, n = len(a), len(b)
    table = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if a[i - 1] == b[j - 1]:
                table[i][j] = table[i - 1][j - 1] + 1
            else:
                table[i][j] = max(table[i - 1][j], table[i][j - 1])
    return table


def diff_ops(a, b):
    "عمليات: قائمة (نوع، سطر) — equal/insert/delete."
    a = [str(x) for x in a]
    b = [str(x) for x in b]
    table = lcs_table(a, b)
    ops = []
    i, j = len(a), len(b)
    while i > 0 or j > 0:
        if i > 0 and j > 0 and a[i - 1] == b[j - 1]:
            ops.append(("equal", a[i - 1]))
            i -= 1
            j -= 1
        elif j > 0 and (i == 0 or table[i][j - 1] >= table[i - 1][j]):
            ops.append(("insert", b[j - 1]))
            j -= 1
        else:
            ops.append(("delete", a[i - 1]))
            i -= 1
    ops.reverse()
    return ops


def unified(a, b, context=2, from_label="أ", to_label="ب"):
    "فرق موحد مبسط."
    context = int(context)
    if context < 0:
        raise ValueError("context must be >= 0")
    ops = diff_ops(a, b)
    out = ["--- " + from_label, "+++ " + to_label]
    changes = [idx for idx, (kind, _l) in enumerate(ops) if kind != "equal"]
    if not changes:
        return ""
    shown = set()
    for idx in changes:
        for k in range(max(0, idx - context), min(len(ops), idx + context + 1)):
            shown.add(k)
    ordered = sorted(shown)
    groups = []
    current = [ordered[0]]
    for prev, cur in zip(ordered, ordered[1:]):
        if cur - prev <= context * 2 + 1:
            current.append(cur)
        else:
            groups.append(current)
            current = [cur]
    groups.append(current)
    for group in groups:
        out.append("@@ @@")
        for idx in group:
            kind, line = ops[idx]
            if kind == "equal":
                out.append("  " + line)
            elif kind == "insert":
                out.append("+ " + line)
            else:
                out.append("- " + line)
    return "\n".join(out)


def changed_count(a, b):
    "عدد الأسطر المضافة والمحذوفة."
    added = removed = 0
    for kind, _line in diff_ops(a, b):
        if kind == "insert":
            added += 1
        elif kind == "delete":
            removed += 1
    return {"added": added, "removed": removed}


def similarity(a, b):
    "تشابه نسبي بين قائمتي أسطر 0..1."
    a, b = list(a), list(b)
    total = max(len(a), len(b))
    if total == 0:
        return 1.0
    table = lcs_table(a, b)
    common = table[len(a)][len(b)]
    return round(common / total, 4)


def word_diff(line_a, line_b):
    "فرق كلمات داخل سطرين."
    words_a = str(line_a or "").split()
    words_b = str(line_b or "").split()
    return diff_ops(words_a, words_b)


__all__ = [
    "lcs_table", "diff_ops", "unified", "changed_count",
    "similarity", "word_diff",
]
