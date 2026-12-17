# -*- coding: utf-8 -*-
"""وحدة VEIO — عدّاد خانق لكل مفتاح (veio_throttle_per_key_counter).

يمنح كل مفتاح حصة إصابات داخل نافذة زمنية ثابتة، حتميًا.

العقد:
- النافذة 60,000 ميلي ثانية افتراضيًا؛ والحد ثابت عند الإنشاء.
- hit يعيد true داخل الحصة وfalse بعد بلوغها.
- مفاتيح مختلفة حصصها مستقلة تمامًا.
- الزمن عدد صحيح غير سالب؛ وغير ذلك مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["ThrottleCounterError", "PerKeyThrottleCounter"]

_DEFAULT_WINDOW_MS = 60000


class ThrottleCounterError(ValueError):
    """خطأ العدّاد الخانق — الرسائل عربية للمستخدم."""


class PerKeyThrottleCounter:
    """عدّاد إصابات لكل مفتاح داخل نافذة زمنية منزلقة."""

    def __init__(self, limit, window_ms=_DEFAULT_WINDOW_MS):
        if isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0:
            raise ThrottleCounterError("الحد يجب أن يكون عددًا صحيحًا موجبًا")
        if isinstance(window_ms, bool) or not isinstance(window_ms, int) or window_ms <= 0:
            raise ThrottleCounterError("النافذة يجب أن تكون عددًا صحيحًا موجبًا")
        self._limit = limit
        self._window_ms = window_ms
        self._hits = {}

    def hit(self, key, ts_ms):
        """يسجّل إصابة للمفتاح ويعيد true إن كانت مسموحة."""
        if not isinstance(key, str) or key == "":
            raise ThrottleCounterError("المفتاح يجب أن يكون نصًا غير فارغ")
        if isinstance(ts_ms, bool) or not isinstance(ts_ms, int) or ts_ms < 0:
            raise ThrottleCounterError("الزمن يجب أن يكون عددًا صحيحًا غير سالب")
        recent = [t for t in self._hits.get(key, []) if t + self._window_ms > ts_ms]
        if len(recent) >= self._limit:
            self._hits[key] = recent
            return False
        recent.append(ts_ms)
        self._hits[key] = recent
        return True

    def remaining(self, key, ts_ms):
        """يعيد عدد الإصابات المتبقية في الحصة الآن."""
        if not isinstance(key, str) or key == "":
            raise ThrottleCounterError("المفتاح يجب أن يكون نصًا غير فارغ")
        if isinstance(ts_ms, bool) or not isinstance(ts_ms, int) or ts_ms < 0:
            raise ThrottleCounterError("الزمن يجب أن يكون عددًا صحيحًا غير سالب")
        recent = [t for t in self._hits.get(key, []) if t + self._window_ms > ts_ms]
        return max(0, self._limit - len(recent))
