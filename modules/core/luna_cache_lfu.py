"""luna_cache_lfu — ذاكرة LFU.

الأقل استخدامًا يُطرد أولًا. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from collections import OrderedDict


class LFUCache:
        "ذاكرة مؤقتة بطرد الأقل استخدامًا."

        def __init__(self, capacity):
                capacity = int(capacity)
                if capacity <= 0:
                        raise ValueError("capacity must be positive")
                self._capacity = capacity
                self._key_to_value = {}
                self._key_to_freq = {}
                self._freq_to_keys = OrderedDict()

        def _touch(self, key):
                "يرفع تكرار مفتاح."
                freq = self._key_to_freq[key]
                keys_bucket = self._freq_to_keys.setdefault(freq, OrderedDict())
                del keys_bucket[key]
                if not keys_bucket:
                        del self._freq_to_keys[freq]
                self._key_to_freq[key] = freq + 1
                self._freq_to_keys.setdefault(freq + 1, OrderedDict())[key] = True

        def get(self, key):
                "يجلب قيمة أو None."
                if key not in self._key_to_value:
                        return None
                self._touch(key)
                return self._key_to_value[key]

        def put(self, key, value):
                "يضيف أو يحدّث مع الطرد."
                if key in self._key_to_value:
                        self._key_to_value[key] = value
                        self._touch(key)
                        return
                if len(self._key_to_value) >= self._capacity:
                        lowest = min(self._freq_to_keys)
                        bucket = self._freq_to_keys[lowest]
                        victim = next(iter(bucket))
                        del bucket[victim]
                        if not bucket:
                                del self._freq_to_keys[lowest]
                        del self._key_to_value[victim]
                        del self._key_to_freq[victim]
                self._key_to_value[key] = value
                self._key_to_freq[key] = 1
                self._freq_to_keys.setdefault(1, OrderedDict())[key] = True

        def __len__(self):
                return len(self._key_to_value)

        def keys(self):
                "المفاتيح الحالية."
                return list(self._key_to_value.keys())


def lfu_trace(capacity, operations):
        "يشغّل أوامر نصية على ذاكرة LFU."
        cache = LFUCache(capacity)
        outputs = []
        for op in operations:
                if op.startswith("put:"):
                        _, key, value = op.split(":", 2)
                        cache.put(key, value)
                elif op.startswith("get:"):
                        outputs.append(cache.get(op.split(":", 1)[1]))
                else:
                        raise ValueError("unknown op")
        return outputs


def frequency_count(values):
        "عدد تكرار كل قيمة كقاموس مرتب تنازليًا."
        from collections import Counter
        counts = Counter(values)
        return dict(sorted(counts.items(), key=lambda kv: (-kv[1], str(kv[0]))))


__all__ = ["LFUCache", "lfu_trace", "frequency_count"]
