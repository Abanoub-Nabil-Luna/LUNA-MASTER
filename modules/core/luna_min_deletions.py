"""luna_min_deletions — أقل حذف.

وصول السلسلة لمتطلبات بترتيب. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def min_deletions_unique(text):
        "أقل حذف لتصبح كل الأحرف فريدة العدد."
        from collections import Counter
        counts = Counter(str(text))
        used = set()
        deletions = 0
        for count in counts.values():
                while count > 0 and count in used:
                        count -= 1
                        deletions += 1
                if count > 0:
                        used.add(count)
        return deletions


def min_deletions_sorted(values):
        "أقل حذف لترتيب تصاعدي صارم."
        values = [int(v) for v in values]
        if not values:
                return 0
        from bisect import bisect_left
        tails = []
        for value in values:
                pos = bisect_left(tails, value)
                if pos == len(tails):
                        tails.append(value)
                else:
                        tails[pos] = value
        return len(values) - len(tails)


def min_deletions_to_balance(text):
        "أقل حذف أو إضافة لتوازن قوسين."
        text = str(text)
        open_needed = 0
        close_needed = 0
        for char in text:
                if char == "(":
                        open_needed += 1
                elif char == ")":
                        if open_needed:
                                open_needed -= 1
                        else:
                                close_needed += 1
        return open_needed + close_needed


def deletions_to_alternate(text):
        "أقل حذف لتناوب حرفين متجاورين مختلفين."
        text = str(text)
        deletions = 0
        for index in range(1, len(text)):
                if text[index] == text[index - 1]:
                        deletions += 1
        return deletions


__all__ = [
        "min_deletions_unique", "min_deletions_sorted",
        "min_deletions_to_balance", "deletions_to_alternate",
]
