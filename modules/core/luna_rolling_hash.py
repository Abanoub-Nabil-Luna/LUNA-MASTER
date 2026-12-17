"""luna_rolling_hash — الهاش المتدحرج.

هاش متدحرج للنوافذ ومطابقة نمط. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

BASE = 256
MOD = 1000000007


def poly_hash(text, base=BASE, mod=MOD):
        "هاش كثير حدود للنص كاملًا."
        result = 0
        for ch in str(text):
                result = (result * base + ord(ch)) % mod
        return result


def rolling_hashes(text, window):
        "هاش كل نافذة بطول محدد عبر التدحرج."
        text = str(text)
        window = int(window)
        if window <= 0:
                raise ValueError("window must be positive")
        if window > len(text):
                return []
        hashes = []
        current = poly_hash(text[:window], base=BASE, mod=MOD)
        hashes.append(current)
        high = pow(BASE, window - 1, MOD)
        for index in range(window, len(text)):
                current = ((current - ord(text[index - window]) * high) * BASE + ord(text[index])) % MOD
                hashes.append(current)
        return hashes


def rabin_karp(text, pattern):
        "مطابقة نمط عبر الهاش المتدحرج مع تحقق فعلي."
        text = str(text)
        pattern = str(pattern)
        n, m = len(text), len(pattern)
        if m == 0:
                return 0
        if m > n:
                return -1
        p_hash = poly_hash(pattern)
        t_hash = poly_hash(text[:m])
        high = pow(BASE, m - 1, MOD)
        for start in range(n - m + 1):
                if t_hash == p_hash and text[start:start + m] == pattern:
                        return start
                if start + m < n:
                        t_hash = ((t_hash - ord(text[start]) * high) * BASE + ord(text[start + m])) % MOD
        return -1


def count_pattern(text, pattern):
        "عدد مواضع النمط مع تداخل."
        text = str(text)
        pattern = str(pattern)
        if not pattern:
                return 0
        count = 0
        start = 0
        while True:
                pos = rabin_karp(text[start:], pattern)
                if pos < 0:
                        break
                count += 1
                start += pos + 1
        return count


__all__ = [
        "poly_hash", "rolling_hashes", "rabin_karp", "count_pattern",
        "BASE", "MOD",
]
