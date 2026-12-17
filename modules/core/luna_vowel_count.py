"""luna_vowel_count — حروف العلة والصمت.

عربي ولاتيني مع تشكيل. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

VOWELS_LATIN = set("aeiouAEIOU")
VOWELS_ARABIC = set("اوية")
HARAKAT = set("َُِْ")
TANWEEN = set("ًٌٍ")
SHADDA = "ّ"


def is_vowel(ch):
    "هل الحرف حرف علة (عربي أو لاتيني)؟"
    ch = str(ch or "")[0:1]
    return ch in VOWELS_LATIN or ch in VOWELS_ARABIC


def count_vowels(text):
    "عدد حروف العلة."
    return sum(1 for ch in str(text or "") if is_vowel(ch))


def count_consonants(text):
    "عدد الصوامت العربية واللاتينية غير حروف العلة."
    total = 0
    for ch in str(text or ""):
        if ch.isalpha() and not is_vowel(ch):
            total += 1
    return total


def vowel_ratio(text):
    "نسبة حروف العلة من الحروف."
    total = sum(1 for ch in str(text or "") if ch.isalpha())
    if total == 0:
        return 0.0
    return round(count_vowels(text) / total, 4)


def count_harakat(text):
    "عدد الحركات العربية."
    return sum(1 for ch in str(text or "") if ch in HARAKAT)


def count_tanween(text):
    "عدد التنوينات."
    return sum(1 for ch in str(text or "") if ch in TANWEEN)


def count_shadda(text):
    "عدد الشدات."
    return str(text or "").count(SHADDA)


def has_tashkeel(text):
    "هل النص مشكول؟"
    return count_harakat(text) > 0 or count_tanween(text) > 0 or count_shadda(text) > 0


def syllable_estimate_latin(word):
    "تقدير مقاطع كلمة لاتينية."
    word = str(word or "").lower()
    if not word:
        return 0
    groups = 0
    previous_vowel = False
    for ch in word:
        current_vowel = ch in "aeiouy"
        if current_vowel and not previous_vowel:
            groups += 1
        previous_vowel = current_vowel
    if word.endswith("e") and groups > 1:
        groups -= 1
    return max(1, groups)


def vowel_positions(text):
    "مواضع حروف العلة (فهارس)."
    return [index for index, ch in enumerate(str(text or "")) if is_vowel(ch)]


def longest_vowel_run(text):
    "أطول تتابع حروف علة متلاصق."
    run = 0
    best = 0
    for ch in str(text or ""):
        if is_vowel(ch):
            run += 1
            best = max(best, run)
        else:
            run = 0
    return best


__all__ = [
    "VOWELS_LATIN", "VOWELS_ARABIC", "HARAKAT", "TANWEEN", "SHADDA",
    "is_vowel", "count_vowels", "count_consonants", "vowel_ratio",
    "count_harakat", "count_tanween", "count_shadda", "has_tashkeel",
    "syllable_estimate_latin", "vowel_positions", "longest_vowel_run",
]
