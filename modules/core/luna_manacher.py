"""luna_manacher — أطول متناظر.

خوارزمية ماناتشر الخطية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def _transform(text):
        "يفصل الأحرف بعلامات لمعالجة الطول الزوجي والفردي بالتساوي."
        return "#" + "#".join(text) + "#"


def manacher_radii(text):
        "أنصاف أقطار التناظر عند كل مركز بعد التحويل."
        s = _transform(str(text))
        size = len(s)
        radii = [0] * size
        center = 0
        right = 0
        for index in range(size):
                if index < right:
                        radii[index] = min(right - index, radii[2 * center - index])
                while (index - radii[index] - 1 >= 0
                       and index + radii[index] + 1 < size
                       and s[index - radii[index] - 1] == s[index + radii[index] + 1]):
                        radii[index] += 1
                if index + radii[index] > right:
                        center = index
                        right = index + radii[index]
        return radii


def longest_palindrome(text):
        "أطول سلسلة متناظرة فرعية."
        text = str(text)
        if not text:
                return ""
        s = _transform(text)
        radii = manacher_radii(text)
        best_center = 0
        best_radius = 0
        for index, radius in enumerate(radii):
                if radius > best_radius:
                        best_radius = radius
                        best_center = index
        start = (best_center - best_radius) // 2
        return text[start:start + best_radius]


def count_palindromic_substrings(text):
        "عدد السلاسل المتناظرة الفرعية (المواضع تُحسب منفصلة)."
        text = str(text)
        if not text:
                return 0
        radii = manacher_radii(text)
        return sum((radius + 1) // 2 for radius in radii)


def is_palindrome(text):
        "فحص متناظر صريح بلا تحويل."
        text = str(text)
        return text == text[::-1]


__all__ = [
        "manacher_radii", "longest_palindrome",
        "count_palindromic_substrings", "is_palindrome",
]
