"""luna_sorted_list_merge — دمج قوائم مرتبة.

عمليات على قوائم مرتبة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
import heapq


def merge_two_sorted(a, b):
        "يدمج قائمتين مرتبتين في واحدة."
        out = []
        i = j = 0
        while i < len(a) and j < len(b):
                if a[i] <= b[j]:
                        out.append(a[i])
                        i += 1
                else:
                        out.append(b[j])
                        j += 1
        out.extend(a[i:])
        out.extend(b[j:])
        return out


def merge_k_sorted(lists):
        "يدمج k قائمة مرتبة عبر كومة."
        heap = []
        for list_index, lst in enumerate(lists):
                if lst:
                        heapq.heappush(heap, (lst[0], list_index, 0))
        out = []
        while heap:
                value, list_index, pos = heapq.heappop(heap)
                out.append(value)
                nxt = pos + 1
                if nxt < len(lists[list_index]):
                        heapq.heappush(heap, (lists[list_index][nxt], list_index, nxt))
        return out


def intersect_sorted(a, b):
        "تقاطع قائمتين مرتبتين."
        out = []
        i = j = 0
        while i < len(a) and j < len(b):
                if a[i] == b[j]:
                        if not out or out[-1] != a[i]:
                                out.append(a[i])
                        i += 1
                        j += 1
                elif a[i] < b[j]:
                        i += 1
                else:
                        j += 1
        return out


def diff_sorted(a, b):
        "عناصر a غير الموجودة في b."
        out = []
        i = j = 0
        while i < len(a):
                if j >= len(b) or a[i] < b[j]:
                        if not out or out[-1] != a[i]:
                                out.append(a[i])
                        i += 1
                elif a[i] > b[j]:
                        j += 1
                else:
                        i += 1
                        j += 1
        return out


def is_sorted(values, descending=False):
        "هل القائمة مرتبة؟"
        if descending:
                return all(values[i] >= values[i + 1] for i in range(len(values) - 1))
        return all(values[i] <= values[i + 1] for i in range(len(values) - 1))


def merge_overlapping_ranges(ranges):
        "يدمج المدى المتداخلة [(بداية, نهاية), ...]."
        if not ranges:
                return []
        ordered = sorted(ranges)
        out = [list(ordered[0])]
        for start, end in ordered[1:]:
                if start <= out[-1][1]:
                        out[-1][1] = max(out[-1][1], end)
                else:
                        out.append([start, end])
        return [tuple(pair) for pair in out]


__all__ = [
        "merge_two_sorted", "merge_k_sorted", "intersect_sorted",
        "diff_sorted", "is_sorted", "merge_overlapping_ranges",
]
