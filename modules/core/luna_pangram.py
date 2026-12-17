"""luna_pangram — الجملة الشاملة.

فحص تغطية الأبجدية كاملة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

ARABIC_ALPHABET = "ابتثجحخدذرزسشصضطظعغفقكلمنهوي"


def is_pangram(text, alphabet="abcdefghijklmnopqrstuvwxyz"):
        "هل الجملة تحوي كل أحرف الأبجدية؟"
        text = str(text).lower()
        present = {ch for ch in text if ch in alphabet}
        return present >= set(alphabet)


def missing_letters(text, alphabet="abcdefghijklmnopqrstuvwxyz"):
        "الأحرف الغائبة من الجملة."
        text = str(text).lower()
        present = {ch for ch in text if ch in alphabet}
        return "".join(ch for ch in alphabet if ch not in present)


def is_arabic_pangram(text):
        "هل الجملة شاملة للأبجدية العربية؟"
        return is_pangram(text, ARABIC_ALPHABET)


def pangram_degree(text, alphabet="abcdefghijklmnopqrstuvwxyz"):
        "نسبة التغطية 0..1 من الأبجدية."
        text = str(text).lower()
        present = {ch for ch in text if ch in alphabet}
        if not alphabet:
                return 1.0
        return round(len(present) / len(set(alphabet)), 4)


def shortest_pangram_cover(text, alphabet="abcdefghijklmnopqrstuvwxyz"):
        "أطول بادئة تجعل الجملة شاملة، أو -1."
        text = str(text).lower()
        needed = set(alphabet)
        seen = set()
        for index, ch in enumerate(text):
                if ch in needed:
                        seen.add(ch)
                        if seen == needed:
                                return index + 1
        return -1


__all__ = [
        "is_pangram", "missing_letters", "is_arabic_pangram",
        "pangram_degree", "shortest_pangram_cover", "ARABIC_ALPHABET",
]
