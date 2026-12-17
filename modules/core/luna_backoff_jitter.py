"""luna_backoff_jitter — تراجع أُسّي مع عشوائية لإعادة المحاولة.

حساب تأخيرات آمنة بحد أقصى. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import random as _random


def exponential_delay(attempt, base=1.0, factor=2.0, max_delay=None):
    "تأخير أسّي: base * factor^(attempt-1)."
    if attempt < 1:
        raise ValueError("attempt must be >= 1")
    if base < 0 or factor < 1:
        raise ValueError("base >= 0 and factor >= 1 required")
    delay = base * (factor ** (attempt - 1))
    if max_delay is not None:
        delay = min(delay, max_delay)
    return round(delay, 4)


def full_jitter(delay, rng=None):
    "عشوائية كاملة: uniform(0, delay)."
    if delay < 0:
        raise ValueError("delay cannot be negative")
    r = rng or _random.random
    return round(r() * delay, 4)


def equal_jitter(delay, rng=None):
    "نصف ثابت ونصف عشوائي."
    if delay < 0:
        raise ValueError("delay cannot be negative")
    r = rng or _random.random
    return round(delay / 2 + r() * (delay / 2), 4)


def decorrelated_jitter(prev_delay, base=1.0, cap=60.0, rng=None):
    "تراجع غير مترابط: uniform(base, min(cap, prev*3))."
    if prev_delay < 0 or base <= 0:
        raise ValueError("invalid prev_delay/base")
    r = rng or _random.random
    high = min(cap, prev_delay * 3)
    return round(r() * (high - base) + base, 4)


def backoff_sequence(attempts, base=1.0, factor=2.0, max_delay=None):
    "سلسلة تأخيرات لعدد محاولات."
    out = []
    for attempt in range(1, attempts + 1):
        out.append(exponential_delay(attempt, base, factor, max_delay))
    return out


def jittered_sequence(attempts, base=1.0, factor=2.0, max_delay=None, mode="full", seed=42):
    "سلسلة مؤجّلة بعشوائية مثبتة البذرة."
    if mode not in ("full", "equal"):
        raise ValueError("mode must be full or equal")
    rng = _random.Random(seed)
    out = []
    for attempt in range(1, attempts + 1):
        delay = exponential_delay(attempt, base, factor, max_delay)
        if mode == "full":
            out.append(full_jitter(delay, rng.random))
        else:
            out.append(equal_jitter(delay, rng.random))
    return out


def should_retry(attempt, max_attempts):
    "قرار إعادة محاولة."
    if max_attempts < 1:
        raise ValueError("max_attempts must be >= 1")
    return attempt < max_attempts


def retry_plan(max_attempts, base=1.0, factor=2.0, max_delay=60.0):
    "خطة كاملة: تأخيرات ومجاميع."
    if max_attempts < 1:
        raise ValueError("max_attempts must be >= 1")
    delays = backoff_sequence(max_attempts, base, factor, max_delay)
    cumulative = []
    total = 0.0
    for d in delays:
        total += d
        cumulative.append(round(total, 4))
    return {"delays": delays, "cumulative": cumulative}


__all__ = [
    "exponential_delay", "full_jitter", "equal_jitter",
    "decorrelated_jitter", "backoff_sequence", "jittered_sequence",
    "should_retry", "retry_plan",
]
