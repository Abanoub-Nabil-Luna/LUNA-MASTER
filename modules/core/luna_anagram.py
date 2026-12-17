"""luna_anagram — فحص الكلمات المتحابعة.

حروف فقط، بدون تشكيل. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

ARABIC_DIACRITICS = set("ًٌٍَُِّْ")


def strip_marks(text):
    "يزيل التشكيل العربي."
    return "".join(ch for ch in str(text) if ch not in ARABIC_DIACRITICS)


def letter_profile(text):
    "قاموس حروف مبسط."
    cleaned = strip_marks(str(text).lower())
    profile = {}
    for char in cleaned:
        if char.isalnum():
            profile[char] = profile.get(char, 0) + 1
    return profile


def is_anagram(a, b):
    "هل النصان متحابعان؟"
    return letter_profile(a) == letter_profile(b)


def anagram_key(text):
    "مفتاح تجميع المتحابعات."
    cleaned = strip_marks(str(text).lower())
    return "".join(sorted(ch for ch in cleaned if ch.isalnum()))


def group_anagrams(words):
    "يجمع المتحابعات في مجموعات."
    groups = {}
    for word in words:
        key = anagram_key(word)
        groups.setdefault(key, []).append(word)
    return list(groups.values())


def anagram_substring(haystack, needle):
    "مواضع نوافذ هي متحابعة للإبرة."
    if not haystack or not needle:
        return []
    need = letter_profile(needle)
    window_size = sum(need.values())
    if window_size > len(haystack):
        return []
    out = []
    window = letter_profile(haystack[:window_size])
    if window == need:
        out.append(0)
    for start in range(1, len(haystack) - window_size + 1):
        leaving = haystack[start - 1]
        entering = haystack[start + window_size - 1]
        if leaving.isalnum():
            window[leaving.lower()] -= 1
            if window[leaving.lower()] == 0:
                del window[leaving.lower()]
        if entering.isalnum():
            key = entering.lower()
            window[key] = window.get(key, 0) + 1
        if window == need:
            out.append(start)
    return out


def difference_letters(a, b):
    "حروف زائدة في كل جهة."
    profile_a = letter_profile(a)
    profile_b = letter_profile(b)
    extra_a = {}
    extra_b = {}
    for char, count in profile_a.items():
        remainder = count - profile_b.get(char, 0)
        if remainder > 0:
            extra_a[char] = remainder
    for char, count in profile_b.items():
        remainder = count - profile_a.get(char, 0)
        if remainder > 0:
            extra_b[char] = remainder
    return extra_a, extra_b


__all__ = [
    "strip_marks", "letter_profile", "is_anagram", "anagram_key",
    "group_anagrams", "anagram_substring", "difference_letters",
]
