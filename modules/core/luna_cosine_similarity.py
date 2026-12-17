"""luna_cosine_similarity — تشابه جيبية للمتجهات.

متجهات رقمية متساوية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import math


def dot_product(a, b):
        "جداء سلمي مع تحقق الطول."
        if len(a) != len(b):
                raise ValueError("length mismatch")
        return sum(x * y for x, y in zip(a, b))


def norm(values):
        "الطول الإقليدي."
        return math.sqrt(sum(float(v) * float(v) for v in values))


def cosine_similarity(a, b):
        "تشابه جيبية -1..1."
        denom = norm(a) * norm(b)
        if denom == 0:
                raise ValueError("zero vector has no direction")
        value = dot_product(a, b) / denom
        return max(-1.0, min(1.0, value))


def cosine_distance(a, b):
        "مسافة جيبية 0..2."
        return 1.0 - cosine_similarity(a, b)


def most_similar(target, candidates):
        "أقرب متجه من مرشحين."
        if not candidates:
                raise ValueError("no candidates")
        scored = []
        for name, vector in candidates:
                scored.append((name, cosine_similarity(target, vector)))
        scored.sort(key=lambda pair: (-pair[1], pair[0]))
        return scored


def similarity_matrix(vectors):
        "مصفوفة تشابه مربعة."
        size = len(vectors)
        matrix = []
        for i in range(size):
                row = []
                for j in range(size):
                        if i == j:
                                row.append(1.0)
                        elif j < i:
                                row.append(matrix[j][i])
                        else:
                                row.append(round(cosine_similarity(vectors[i], vectors[j]), 6))
                matrix.append(row)
        return matrix


__all__ = ["dot_product", "norm", "cosine_similarity", "cosine_distance", "most_similar", "similarity_matrix"]
