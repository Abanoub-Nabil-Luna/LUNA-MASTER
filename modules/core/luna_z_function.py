"""luna_z_function — دالة Z للسلاسل.

أطول بادئة مشتركة من كل موضع. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def z_function(text):
        "دالة Z: Z[i] = أطول بادئة مشتركة مع اللاحقة من i."
        text = str(text)
        size = len(text)
        z = [0] * size
        z[0] = size if size else 0
        left = right = 0
        for index in range(1, size):
                if index < right:
                        z[index] = min(right - index, z[index - left])
                while index + z[index] < size and text[z[index]] == text[index + z[index]]:
                        z[index] += 1
                if index + z[index] > right:
                        left, right = index, index + z[index]
        return z


def z_find_all(text, pattern):
        "مواضع النمط عبر دالة Z."
        pattern = str(pattern)
        text = str(text)
        if not pattern or len(pattern) > len(text):
                return []
        combined = pattern + "\x00" + text
        z = z_function(combined)
        pattern_length = len(pattern)
        return [i - pattern_length - 1 for i, value in enumerate(z) if value >= pattern_length and i > pattern_length]


def z_count(text, pattern):
        "عدد الظهور."
        return len(z_find_all(text, pattern))


def is_rotation_z(a, b):
        "هل b دورة لـ a عبر Z على a+a؟"
        a = str(a)
        b = str(b)
        if len(a) != len(b) or not a:
                return False
        z = z_function(b + "\x00" + a + a)
        return any(value >= len(a) for value in z[len(b) + 1:])


def distinct_substrings_bruteforce(text, max_check=2000):
        "عدد السلاسل الفرعية المميزة (فحص محدود)."
        text = str(text)
        if len(text) > int(max_check):
                raise ValueError("text too long for bruteforce")
        seen = set()
        size = len(text)
        for start in range(size):
                for end in range(start + 1, size + 1):
                        seen.add(text[start:end])
        return len(seen)


__all__ = ["z_function", "z_find_all", "z_count", "is_rotation_z", "distinct_substrings_bruteforce"]
