"""luna_bloom_filter — مرشح بلوم احتمالي بثلاث دوال تجزئة.

إضافة واحتمالية عضوية مع أخطاء إيجابية محسوبة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import hashlib as _hashlib
import math as _math


class BloomFilter:
    "مرشح بلوم بحجم بتات وعدد دوال تجزئة."

    def __init__(self, capacity, error_rate=0.01):
        capacity = int(capacity)
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if not 0 < error_rate < 1:
            raise ValueError("error_rate must be in (0, 1)")
        self.capacity = capacity
        self.error_rate = error_rate
        self.size_bits = int(-capacity * _math.log(error_rate) / (_math.log(2) ** 2)) + 1
        self.hash_count = max(1, int((self.size_bits / capacity) * _math.log(2)))
        self.bits = bytearray((self.size_bits + 7) // 8)
        self.added = 0

    def _hashes(self, item):
        data = str(item).encode("utf-8")
        digest = _hashlib.sha256(data).digest()
        h1 = int.from_bytes(digest[:8], "big")
        h2 = int.from_bytes(digest[8:16], "big") | 1
        for i in range(self.hash_count):
            yield (h1 + i * h2) % self.size_bits

    def _test_bit(self, index):
        return bool(self.bits[index // 8] & (1 << (index % 8)))

    def _set_bit(self, index):
        self.bits[index // 8] |= 1 << (index % 8)

    def add(self, item):
        "يضيف عنصرًا."
        for index in self._hashes(item):
            self._set_bit(index)
        self.added += 1

    def might_contain(self, item):
        "قد يحتوي (بدون إنكار خاطئ)."
        return all(self._test_bit(index) for index in self._hashes(item))

    def definitely_not(self, item):
        "مؤكد غير موجود."
        return not self.might_contain(item)

    def current_error_rate(self):
        "نسبة الخطأ الفعلية التقديرية."
        if self.added == 0:
            return 0.0
        set_ratio = self._set_fraction()
        return round(set_ratio ** self.hash_count, 6)

    def _set_fraction(self):
        set_bits = sum(bin(b).count("1") for b in self.bits)
        return set_bits / self.size_bits

    def estimated_fill(self):
        "نسبة الامتلاء."
        return round(self._set_fraction(), 4)

    def __len__(self):
        return self.added


def optimal_params(capacity, error_rate):
    "يحسب الحجم المثالي للبتات وعدد الدوال."
    if capacity <= 0 or not 0 < error_rate < 1:
        raise ValueError("invalid parameters")
    m = int(-capacity * _math.log(error_rate) / (_math.log(2) ** 2)) + 1
    k = max(1, int((m / capacity) * _math.log(2)))
    return m, k


def false_positive_estimate(filter_, items):
    "نسبة الإنذارات الخاطئة على دفعة عناصر غير مضافة."
    if not items:
        return 0.0
    hits = sum(1 for x in items if filter_.might_contain(x))
    return round(hits / len(items), 4)


__all__ = [
    "BloomFilter", "optimal_params", "false_positive_estimate",
]
