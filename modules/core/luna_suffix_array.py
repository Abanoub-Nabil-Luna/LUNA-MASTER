"""luna_suffix_array — مصفوفة اللاحقات.

ترتيب اللاحقات والبحث. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def suffix_array(text):
        "مصفوفة مواضع اللاحقات مرتبة معجميًا."
        text = str(text)
        size = len(text)
        return sorted(range(size), key=lambda i: text[i:])


def kasai_lcp(text, sa):
        "أطول بادئة مشتركة بين لاحقات متجاورة."
        text = str(text)
        size = len(text)
        rank = [0] * size
        for index, position in enumerate(sa):
                rank[position] = index
        lcp = [0] * size
        matched = 0
        for position in range(size):
                if rank[position] > 0:
                        other = sa[rank[position] - 1]
                        while (position + matched < size and other + matched < size
                               and text[position + matched] == text[other + matched]):
                                matched += 1
                        lcp[rank[position]] = matched
                        if matched:
                                matched -= 1
                else:
                        matched = 0
        return lcp


def count_occurrences(text, pattern, sa=None):
        "عدد مرات ظهور النمط عبر بحث ثنائي على المصفوفة."
        text = str(text)
        sa = suffix_array(text) if sa is None else list(sa)
        size = len(text)
        length = len(pattern)

        def lower_bound():
                lo, hi = 0, size
                while lo < hi:
                        mid = (lo + hi) // 2
                        if text[sa[mid]:sa[mid] + length] < pattern:
                                lo = mid + 1
                        else:
                                hi = mid
                return lo

        def upper_bound():
                lo, hi = 0, size
                while lo < hi:
                        mid = (lo + hi) // 2
                        if text[sa[mid]:sa[mid] + length] <= pattern:
                                lo = mid + 1
                        else:
                                hi = mid
                return lo

        return upper_bound() - lower_bound()


def longest_repeated_substring(text):
        "أطول سلسلة مكررة عبر مصفوفة اللاحقات."
        text = str(text)
        sa = suffix_array(text)
        lcp = kasai_lcp(text, sa)
        best = ""
        for value in lcp:
                if len(text[:value]) > len(best):
                        best = text[:value]
        return best


__all__ = [
        "suffix_array", "kasai_lcp", "count_occurrences",
        "longest_repeated_substring",
]
