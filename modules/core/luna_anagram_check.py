"""luna_anagram_check — فحص التحرّف الحرفي.

مقارنة أحرف الكلمات بلا ترتيب. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def normalize_word(word):
        "أحرف صغيرة مع تجاهل الفراغات وعلامات الترقيم."
        word = str(word).lower()
        return "".join(ch for ch in word if ch.isalnum())


def is_anagram(left, right, ignore_case=True):
        "هل الكلمتان تحرفان حرفيان؟"
        left = str(left)
        right = str(right)
        if ignore_case:
                left = normalize_word(left)
                right = normalize_word(right)
        return sorted(left) == sorted(right) and left != "" and left == right


def is_anagram_counts(left, right):
        "نفس الفحص بعدّ الأحرف."
        left = normalize_word(left)
        right = normalize_word(right)
        counts = {}
        for ch in left:
                counts[ch] = counts.get(ch, 0) + 1
        for ch in right:
                if ch not in counts:
                        return False
                counts[ch] -= 1
                if counts[ch] == 0:
                        del counts[ch]
        return not counts


def anagram_signature(word):
        "توقيع الكلمة: أحرف مرتبة."
        return "".join(sorted(normalize_word(word)))


def anagram_pairs(words):
        "عدد أزواج التحرّف في قائمة كلمات."
        words = list(words)
        signatures = [anagram_signature(w) for w in words]
        counts = {}
        for sig in signatures:
                counts[sig] = counts.get(sig, 0) + 1
        total = 0
        for count in counts.values():
                total += count * (count - 1) // 2
        return total


def min_removals_to_anagram(left, right):
        "أقل عدد أحرف لحذف لتحويلهما تحرفين."
        left = normalize_word(left)
        right = normalize_word(right)
        counts = {}
        for ch in left:
                counts[ch] = counts.get(ch, 0) + 1
        for ch in right:
                counts[ch] = counts.get(ch, 0) - 1
        return sum(abs(v) for v in counts.values())


__all__ = [
        "normalize_word", "is_anagram", "is_anagram_counts",
        "anagram_signature", "anagram_pairs", "min_removals_to_anagram",
]
