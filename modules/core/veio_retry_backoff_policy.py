# -*- coding: utf-8 -*-
"""وحدة VEIO — سياسة التراجع التصاعدي لإعادة المحاولة (veio_retry_backoff_policy).

تحسب فترات الانتظار بين محاولات إعادة المحاولة بتراجع تصاعدي حتمي:
delay = min(base × factor^(attempt-1), max) — بلا jitter ولا ساعة،
حتى تكون الاختبارات والسلوك قابلين للتنبؤ تمامًا.

العقد:
- رقم المحاولة يبدأ من 1؛ الأساس عامل صحيح ≥ 1؛ السقف ≥ الأساس.
- الناتج حتمي بالملّي ثانية كأعداد صحيحة.
- أي معامل غير صحيح (نوع أو نطاق) يرفع BackoffError برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا شبكة ولا ملفات ولا نوم فعلي.
"""

from typing import List

__all__ = ["BackoffError", "backoff_delay", "schedule_delays", "attempts_until_cap", "validate_params"]


class BackoffError(ValueError):
    """خطأ سياسة التراجع — الرسائل عربية للمستخدم."""


def validate_params(base_ms: int, factor: int, max_ms: int) -> None:
    """يفرض صحة المعاملات: أنواع صحيحة ونطاقات منطقية.

    العقد: base_ms ≥ 1؛ factor ≥ 1؛ max_ms ≥ base_ms؛ والقيم المنطقية
    (bool) مرفوضة رغم أنها أعداد في بايثون.
    """
    for name, value in (("base_ms", base_ms), ("factor", factor), ("max_ms", max_ms)):
        if not isinstance(value, int) or isinstance(value, bool):
            raise BackoffError("المعامل " + name + " يجب أن يكون عددًا صحيحًا")
    if base_ms < 1:
        raise BackoffError("base_ms يجب أن يكون 1 على الأقل، ووصل: " + str(base_ms))
    if factor < 1:
        raise BackoffError("factor يجب أن يكون 1 على الأقل، ووصل: " + str(factor))
    if max_ms < base_ms:
        raise BackoffError("max_ms يجب أن يكون ≥ base_ms")


def backoff_delay(attempt: int, base_ms: int = 500, factor: int = 2, max_ms: int = 30000) -> int:
    """يعيد مهلة الانتظار بالملّي ثانية لمحاولة معينة.

    أمثلة:
    - attempt=1 تعطي base_ms نفسها.
    - مع base=500 وfactor=2: المحاولات تعطي 500، 1000، 2000…

    العقد: attempt ≥ 1؛ والناتج ≤ max_ms دائمًا؛ والمحاولة 1 تساوي
    base_ms ما لم يكن السقف أقل منها (مرفوض إذًا في التحقق).
    """
    if not isinstance(attempt, int) or isinstance(attempt, bool):
        raise BackoffError("رقم المحاولة يجب أن يكون عددًا صحيحًا")
    if attempt < 1:
        raise BackoffError("رقم المحاولة يبدأ من 1، ووصل: " + str(attempt))
    validate_params(base_ms, factor, max_ms)
    delay = base_ms
    for _step in range(1, attempt):
        delay = delay * factor
        if delay >= max_ms:
            return max_ms
    return min(delay, max_ms)


def schedule_delays(attempts: int, base_ms: int = 500, factor: int = 2, max_ms: int = 30000) -> List[int]:
    """يبني قائمة المهول من المحاولة 1 حتى attempts.

    العقد: طول القائمة = attempts؛ وكل عنصر يساوي backoff_delay لنفس
    المحاولة؛ والقائمة غير متناقصة.
    """
    if not isinstance(attempts, int) or isinstance(attempts, bool):
        raise BackoffError("عدد المحاولات يجب أن يكون عددًا صحيحًا")
    if attempts < 1:
        raise BackoffError("عدد المحاولات يجب أن يكون 1 على الأقل")
    validate_params(base_ms, factor, max_ms)
    delays: List[int] = []
    for attempt in range(1, attempts + 1):
        delays.append(backoff_delay(attempt, base_ms, factor, max_ms))
    return delays


def attempts_until_cap(base_ms: int = 500, factor: int = 2, max_ms: int = 30000, hard_limit: int = 64) -> int:
    """يعيد رقم أول محاولة تصل للسقف، مع حد أقصى للحماية من الحلقة.

    العقد: الناتج ≤ hard_limit؛ وإن لم يصل السقف خلاله رُفض الطلب؛
    وfactor=1 مع base=max يعطي 1 مباشرة.
    """
    validate_params(base_ms, factor, max_ms)
    if not isinstance(hard_limit, int) or isinstance(hard_limit, bool) or hard_limit < 1:
        raise BackoffError("حد الحماية يجب أن يكون عددًا صحيحًا 1 على الأقل")
    if base_ms == max_ms:
        return 1
    for attempt in range(1, hard_limit + 1):
        if backoff_delay(attempt, base_ms, factor, max_ms) >= max_ms:
            return attempt
    raise BackoffError("لم يصل التراجع للسقف خلال " + str(hard_limit) + " محاولة")

