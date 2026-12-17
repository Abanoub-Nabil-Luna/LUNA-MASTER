"""luna_rabin_karp — بحث نمط بتجزئة دائرية.

نافذة مجزأة ومطابقة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

BASE = 256
MODULUS = 1000000007


def _hash_window(text, length):
        "تجزئة أول نافذة."
        value = 0
        for index in range(length):
                value = (value * BASE + ord(text[index])) % MODULUS
        return value


def rabin_karp_find_all(text, pattern):
        "كل مواضع النمط بتجزئة متدحرجة."
        text = str(text)
        pattern = str(pattern)
        pattern_length = len(pattern)
        text_length = len(text)
        if pattern_length == 0 or pattern_length > text_length:
                return []
        pattern_hash = _hash_window(pattern, pattern_length)
        window_hash = _hash_window(text, pattern_length)
        high_order = pow(BASE, pattern_length - 1, MODULUS)
        positions = []
        for start in range(text_length - pattern_length + 1):
                if window_hash == pattern_hash and text[start:start + pattern_length] == pattern:
                        positions.append(start)
                if start + pattern_length < text_length:
                        window_hash = (
                                (window_hash - ord(text[start]) * high_order) * BASE
                                + ord(text[start + pattern_length])
                        ) % MODULUS
        return positions


def rabin_karp_first(text, pattern):
        "أول ظهور أو -1."
        positions = rabin_karp_find_all(text, pattern)
        return positions[0] if positions else -1


def rabin_karp_count(text, pattern):
        "عدد الظهور."
        return len(rabin_karp_find_all(text, pattern))


def rolling_hashes(text, length):
        "تجزئات كل النوافذ بطول معين."
        text = str(text)
        length = int(length)
        if length <= 0 or length > len(text):
                return []
        hashes = [_hash_window(text, length)]
        high_order = pow(BASE, length - 1, MODULUS)
        for start in range(len(text) - length):
                next_hash = (
                        (hashes[-1] - ord(text[start]) * high_order) * BASE
                        + ord(text[start + length])
                ) % MODULUS
                hashes.append(next_hash)
        return hashes


def find_repeated_substring(text, length):
        "أول سلسلة فرعية مكررة بطول معين."
        if length <= 0 or length > len(text) - 1:
                return None
        hashes = rolling_hashes(text, length)
        seen = {}
        for index, value in enumerate(hashes):
                window = text[index:index + length]
                if value in seen and text[seen[value]:seen[value] + length] == window:
                        return window
                seen[value] = index
        return None


__all__ = ["rabin_karp_find_all", "rabin_karp_first", "rabin_karp_count", "rolling_hashes", "find_repeated_substring"]
