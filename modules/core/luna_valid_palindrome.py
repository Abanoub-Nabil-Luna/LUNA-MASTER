"""luna_valid_palindrome — فحص متناظر نصي.

تجاهل غير الأحرف ومؤشران متقابلان. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def clean_text(text):
        "أحرف أبجدية رقمية صغيرة فقط."
        return "".join(ch.lower() for ch in str(text) if ch.isalnum())


def is_valid_palindrome(text):
        "هل النص متناظرًا متجاهلًا الفراغات والترقيم؟"
        cleaned = clean_text(text)
        return cleaned == cleaned[::-1]


def is_palindrome_two_pointers(text):
        "فحص بمؤشرين بلا نسخ."
        cleaned = clean_text(text)
        left, right = 0, len(cleaned) - 1
        while left < right:
                if cleaned[left] != cleaned[right]:
                        return False
                left += 1
                right -= 1
        return True


def valid_palindrome_after_one_delete(text):
        "هل يصبح متناظرًا بعد حذف حرف واحد على الأكثر؟"
        cleaned = clean_text(text)
        left, right = 0, len(cleaned) - 1
        while left < right:
                if cleaned[left] != cleaned[right]:
                    skip_left = cleaned[left + 1:right + 1]
                    skip_right = cleaned[left:right]
                    return skip_left == skip_left[::-1] or skip_right == skip_right[::-1]
                left += 1
                right -= 1
        return True


def longest_palindromic_prefix(text):
        "أطول بادئة متناظرة."
        cleaned = clean_text(text)
        for end in range(len(cleaned), 0, -1):
                piece = cleaned[:end]
                if piece == piece[::-1]:
                        return piece
        return ""


__all__ = [
        "clean_text", "is_valid_palindrome", "is_palindrome_two_pointers",
        "valid_palindrome_after_one_delete", "longest_palindromic_prefix",
]
