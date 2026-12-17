# -*- coding: utf-8 -*-
"""سياسات تراجع محلية — النظام #21 (محلي فقط).

مقارنة سياسات تراجع: ثابت، خطي، أسي، فيبوناتشي —
بسقف وحد محاولات، واختيار الأنسب حسب الحالة.
"""

from __future__ import annotations

from typing import Any, Dict, List

STRATEGIES = ("fixed", "linear", "exponential", "fibonacci")


class BackoffError(ValueError):
    """خطأ تحقق في سياسة التراجع."""


def _fib(n: int) -> int:
    a, b = 1, 1
    for _ in range(max(0, n - 1)):
        a, b = b, a + b
    return a


def delay_ms(strategy: str, attempt: int, base_ms: int = 1_000,
             max_ms: int = 60_000) -> int:
    """تأخير المحاولة رقم attempt (تبدأ 1) حسب الاستراتيجية."""
    if strategy not in STRATEGIES:
        raise BackoffError("استراتيجية غير معروفة: " + str(strategy))
    if not isinstance(attempt, int) or attempt < 1 or attempt > 50:
        raise BackoffError("رقم محاولة خارج 1..50")
    if not isinstance(base_ms, int) or base_ms < 100:
        raise BackoffError("الأساس ≥ 100 مللي ثانية")
    if max_ms < base_ms:
        raise BackoffError("السقف ≥ الأساس")
    if strategy == "fixed":
        raw = base_ms
    elif strategy == "linear":
        raw = base_ms * attempt
    elif strategy == "exponential":
        raw = base_ms * (2 ** (attempt - 1))
    else:
        raw = base_ms * _fib(attempt)
    return int(min(raw, max_ms))


def compare_strategies(attempt: int, base_ms: int = 1_000,
                       max_ms: int = 60_000) -> Dict[str, int]:
    """تأخير كل استراتيجية عند محاولة معينة."""
    return {s: delay_ms(s, attempt, base_ms, max_ms) for s in STRATEGIES}


def recommend(error_rate: float) -> str:
    """توصية استراتيجية: أخطاء نادرة → ثابت، متوسطة → خطي،
    عالية → أسي، شديدة → فيبوناتشي."""
    if not isinstance(error_rate, (int, float)) or not 0 <= error_rate <= 1:
        raise BackoffError("معدل خطأ بين 0 و1")
    if error_rate < 0.1:
        return "fixed"
    if error_rate < 0.3:
        return "linear"
    if error_rate < 0.6:
        return "exponential"
    return "fibonacci"
