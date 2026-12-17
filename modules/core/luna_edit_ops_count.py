"""luna_edit_ops_count — عمليات التحرير.

أنواع عمليات التحرير اللازمة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def edit_operations(a, b):
        "قائمة عمليات لتحويل a إلى b."
        a = str(a)
        b = str(b)
        m, n = len(a), len(b)
        dp = [[0] * (n + 1) for _ in range(m + 1)]
        for i in range(m + 1):
                dp[i][0] = i
        for j in range(n + 1):
                dp[0][j] = j
        for i in range(1, m + 1):
                for j in range(1, n + 1):
                        if a[i - 1] == b[j - 1]:
                                dp[i][j] = dp[i - 1][j - 1]
                        else:
                                dp[i][j] = 1 + min(dp[i - 1][j], dp[i][j - 1], dp[i - 1][j - 1])
        operations = []
        i, j = m, n
        while i > 0 or j > 0:
                if i > 0 and j > 0 and a[i - 1] == b[j - 1]:
                        i -= 1
                        j -= 1
                elif i > 0 and j > 0 and dp[i][j] == dp[i - 1][j - 1] + 1:
                        operations.append(("replace", i - 1, b[j - 1]))
                        i -= 1
                        j -= 1
                elif i > 0 and dp[i][j] == dp[i - 1][j] + 1:
                        operations.append(("delete", i - 1, a[i - 1]))
                        i -= 1
                else:
                        operations.append(("insert", j - 1, b[j - 1]))
                        j -= 1
        operations.reverse()
        return operations


def counts_by_type(operations):
        "عدد العمليات لكل نوع."
        counts = {"replace": 0, "delete": 0, "insert": 0}
        for op in operations:
                counts[op[0]] += 1
        return counts


def only_substitutions(a, b):
        "هل التحويل استبدالًا فقط (نفس الطول)؟"
        operations = edit_operations(a, b)
        return all(op[0] == "replace" for op in operations)


def common_prefix_ops(a, b):
        "عدد عمليات ما بعد البادئة المشتركة."
        prefix = 0
        for ca, cb in zip(str(a), str(b)):
                if ca != cb:
                        break
                prefix += 1
        return len(edit_operations(str(a)[prefix:], str(b)[prefix:]))


__all__ = [
        "edit_operations", "counts_by_type", "only_substitutions", "common_prefix_ops",
]
