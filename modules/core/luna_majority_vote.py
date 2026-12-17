"""luna_majority_vote — تصويت الأغلبية.

عنصران محتملان بأغلبية ثلث. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from collections import Counter


def majority_two_candidates(values):
        "عناصر تظهر أكثر من n/3 مرة."
        values = list(values)
        if not values:
                return []
        first = second = None
        count1 = count2 = 0
        for value in values:
                if first == value:
                        count1 += 1
                elif second == value:
                        count2 += 1
                elif count1 == 0:
                        first, count1 = value, 1
                elif count2 == 0:
                        second, count2 = value, 1
                else:
                        count1 -= 1
                        count2 -= 1
        result = []
        threshold = len(values) // 3
        for candidate in {first, second}:
                if candidate is not None and sum(1 for v in values if v == candidate) > threshold:
                        result.append(candidate)
        return sorted(result, key=str)


def boyer_moore_vote(values, threshold_count=2):
        "تصويت عام بعدد مرشحين محدد."
        values = list(values)
        threshold_count = max(1, int(threshold_count))
        candidates = {}
        for value in values:
                if value in candidates:
                        candidates[value] += 1
                elif len(candidates) < threshold_count:
                        candidates[value] = 1
                else:
                        for key in list(candidates):
                                candidates[key] -= 1
                                if candidates[key] == 0:
                                        del candidates[key]
        limit = len(values) // (threshold_count + 1)
        out = []
        for candidate in candidates:
                if sum(1 for v in values if v == candidate) > limit:
                        out.append(candidate)
        return sorted(out, key=str)


def election_winner(votes):
        "الفائز بأكثر الأصوات (تعادل: الأصغر)."
        votes = list(votes)
        if not votes:
                return None
        counts = Counter(votes)
        best = max(counts.values())
        winners = sorted([v for v, c in counts.items() if c == best], key=str)
        return winners[0]


def vote_shares(votes):
        "نصيب كل مرشح من الأصوات."
        votes = list(votes)
        if not votes:
                return {}
        counts = Counter(votes)
        total = len(votes)
        return {candidate: round(count * 100.0 / total, 2) for candidate, count in counts.items()}


__all__ = [
        "majority_two_candidates", "boyer_moore_vote",
        "election_winner", "vote_shares",
]
