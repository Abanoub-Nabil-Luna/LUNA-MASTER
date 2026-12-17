"""luna_rolling_hash — تجزئة متدحرجة.

هاش رابين-كارب لمقارنة الأجزاء. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


DEFAULT_BASE = 256
DEFAULT_MOD = 1_000_000_007


def polynomial_hash(text, base=DEFAULT_BASE, mod=DEFAULT_MOD):
        "هاش كثير حدود لنص."
        text = str(text)
        base = int(base)
        mod = int(mod)
        value = 0
        for ch in text:
                value = (value * base + ord(ch)) % mod
        return value


def rolling_hashes(text, window, base=DEFAULT_BASE, mod=DEFAULT_MOD):
        "هاش كل نافذة متدحرجة."
        text = str(text)
        window = int(window)
        base = int(base)
        mod = int(mod)
        if window <= 0 or window > len(text):
                return []
        power = pow(base, window - 1, mod)
        current = polynomial_hash(text[:window], base, mod)
        hashes = [current]
        for index in range(window, len(text)):
                current = ((current - ord(text[index - window]) * power) * base + ord(text[index])) % mod
                hashes.append(current)
        return hashes


def find_pattern_rolling(text, pattern, base=DEFAULT_BASE, mod=DEFAULT_MOD):
        "مواضع النمط عبر تجزئة متدحرجة مع تحقق صريح."
        text = str(text)
        pattern = str(pattern)
        size = len(pattern)
        if size == 0:
                return list(range(len(text) + 1))
        if size > len(text):
                return []
        pattern_hash = polynomial_hash(pattern, base, mod)
        hashes = rolling_hashes(text, size, base, mod)
        matches = []
        for offset, window_hash in enumerate(hashes):
                if window_hash == pattern_hash and text[offset:offset + size] == pattern:
                        matches.append(offset)
        return matches


def has_duplicate_substring(text, length):
        "هل توجد جزء متكرر بطول معين؟"
        text = str(text)
        length = int(length)
        if length <= 0 or length > len(text):
                return False
        seen = {}
        for offset, h in enumerate(rolling_hashes(text, length)):
                if h in seen:
                        for other in seen[h]:
                                if text[other:other + length] == text[offset:offset + length]:
                                        return True
                        seen[h].append(offset)
                else:
                        seen[h] = [offset]
        return False


def longest_repeated_rolling(text, max_length=None):
        "أطول جزء متكرر بتجزئة (بحث ثنائي على الطول)."
        text = str(text)
        size = len(text)
        if max_length is None:
                max_length = size - 1
        max_length = min(int(max_length), size - 1)
        best = ""
        lo, hi = 1, max_length
        while lo <= hi:
                mid = (lo + hi) // 2
                if has_duplicate_substring(text, mid):
                        best = text[:mid]
                        lo = mid + 1
                else:
                        hi = mid - 1
        return best


__all__ = [
        "polynomial_hash", "rolling_hashes", "find_pattern_rolling",
        "has_duplicate_substring", "longest_repeated_rolling",
]
