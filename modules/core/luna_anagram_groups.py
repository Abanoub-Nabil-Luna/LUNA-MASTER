"""luna_anagram_groups — تجميع التحرّفات.

مجموعات الكلمات المتحرفة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def group_anagrams(words):
        "قوائم الكلمات المتحرفة معًا (تُحفظ أصول الكلمات)."
        groups = {}
        for word in words:
                word = str(word)
                signature = "".join(sorted(word.lower()))
                groups.setdefault(signature, []).append(word)
        return list(groups.values())


def anagram_buckets(words):
        "قاموس التوقيع → الكلمات."
        buckets = {}
        for word in words:
                word = str(word)
                signature = "".join(sorted(word.lower()))
                buckets.setdefault(signature, []).append(word)
        return buckets


def largest_anagram_group(words):
        "أكبر مجموعة تحرّف."
        groups = group_anagrams(words)
        if not groups:
                return []
        return max(groups, key=len)


def count_anagram_groups(words):
        "عدد المجموعات."
        return len(group_anagrams(words))


def anagram_of_from_dict(word, dictionary):
        "كل كلمات المعجم المتحرفة مع كلمة معينة."
        word = str(word).lower()
        signature = "".join(sorted(word))
        return [w for w in dictionary if "".join(sorted(str(w).lower())) == signature and str(w).lower() != word]


__all__ = [
        "group_anagrams", "anagram_buckets", "largest_anagram_group",
        "count_anagram_groups", "anagram_of_from_dict",
]
