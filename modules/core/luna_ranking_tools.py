"""luna_ranking_tools — أدوات الترتيب.

مراتب ونسب مئوية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def dense_ranks(scores):
        "المراتب الكثيفة (متساوي النقاط = نفس الرتبة)."
        scores = list(scores)
        distinct = sorted(set(scores), reverse=True)
        rank_of = {score: i + 1 for i, score in enumerate(distinct)}
        return [rank_of[score] for score in scores]


def standard_ranks(scores):
        "المراتب القياسية (تنافسية)."
        ordered = sorted(scores, reverse=True)
        return [ordered.index(score) + 1 for score in scores]


def percentile_ranks(scores):
        "نسبة مئوية لكل قيمة (0-100)."
        scores = list(scores)
        n = len(scores)
        if n == 0:
                return []
        out = []
        for value in scores:
            below = sum(1 for other in scores if other < value)
            out.append(round(below * 100 / n, 2))
        return out


def top_ranks(scores, k):
        "أعلى k قيم مع مراتبها."
        k = int(k)
        if k < 0:
                raise ValueError("k must be >= 0")
        ordered = sorted(scores, reverse=True)[:k]
        return list(zip(ordered, dense_ranks(ordered)))


def rank_of_value(scores, value):
        "رتبة قيمة معينة، أو None."
        if value not in scores:
                return None
        distinct = sorted(set(scores), reverse=True)
        return distinct.index(value) + 1


def leaderboard(scores_names):
        "لوحة صدارة من أزواج (اسم, نقاط)."
        return sorted(scores_names, key=lambda pair: (-pair[1], pair[0]))


__all__ = [
        "dense_ranks", "standard_ranks", "percentile_ranks",
        "top_ranks", "rank_of_value", "leaderboard",
]
