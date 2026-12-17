"""luna_palindrome_check — فحص المتناظرات.

نصوص وأعداد بتجاهل التشكيل وعلامات الترقيم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re

ARABIC_DIACRITICS = set("ًٌٍَُِّْ")


def normalize_text(text):
    "ينظف النص: بلا تشكيل ولا ترقيم ولا مسافات، صغير الحروف."
    text = "".join(ch for ch in str(text or "") if ch not in ARABIC_DIACRITICS)
    return _re.sub(r"[^\w\u0600-\u06FF]", "", text).lower()


def is_palindrome(text):
    "هل النص متناظر بعد التطبيع؟"
    clean = normalize_text(text)
    if not clean:
        return False
    return clean == clean[::-1]


def is_palindrome_strict(text):
    "متناظر حرفيًا بلا تطبيع."
    text = str(text or "")
    return bool(text) and text == text[::-1]


def is_number_palindrome(number):
    "هل العدد متناظر؟"
    number = str(int(number))
    return number == number[::-1]


def longest_palindrome_substring(text):
    "أطول مقطع متناظر (من نص مطبع)."
    clean = normalize_text(text)
    if not clean:
        return ""
    best = clean[0]
    for start in range(len(clean)):
        for end in range(start + len(best) + 1, len(clean) + 1):
            candidate = clean[start:end]
            if candidate == candidate[::-1]:
                best = candidate
    return best


def palindrome_partitions_min(text):
    "أقل عدد تقسيمات لمقاطع متناظرة."
    clean = normalize_text(text)
    if not clean:
        return 0
    size = len(clean)
    cuts = [0] * size
    for i in range(size):
        if is_palindrome(clean[:i + 1]):
            cuts[i] = 0
            continue
        cuts[i] = min(cuts[j] + 1 for j in range(i)
                      if is_palindrome(clean[j + 1:i + 1]))
    return cuts[-1]


def count_palindromic_substrings(text, min_length=1):
    "عدد المقاطع المتناظرة الفريدة."
    clean = normalize_text(text)
    found = set()
    for start in range(len(clean)):
        for end in range(start + int(min_length), len(clean) + 1):
            candidate = clean[start:end]
            if candidate == candidate[::-1]:
                found.add(candidate)
    return len(found)


def near_palindrome(text, max_edits=1):
    "هل يمكن جعله متناظرًا بحذف حتى n حرفًا؟"
    clean = normalize_text(text)

    def check(left, right, budget):
        while left < right:
            if clean[left] == clean[right]:
                left += 1
                right -= 1
                continue
            if budget == 0:
                return False
            return (check(left + 1, right, budget - 1)
                    or check(left, right - 1, budget - 1))
        return True

    return check(0, len(clean) - 1, int(max_edits))


def mirror_word(text):
    "يرجع النص معكوسًا مع تمييز إن كان متناظرًا."
    reversed_text = str(text or "")[::-1]
    return {"original": text, "reversed": reversed_text,
            "palindrome": is_palindrome(text)}


__all__ = [
    "normalize_text", "is_palindrome", "is_palindrome_strict",
    "is_number_palindrome", "longest_palindrome_substring",
    "palindrome_partitions_min", "count_palindromic_substrings",
    "near_palindrome", "mirror_word",
]
