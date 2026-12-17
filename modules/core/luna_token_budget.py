"""Token-budget batcher for text payloads (pure, honest accounting).

Packs an ordered list of text payloads into batches under an explicit word
budget: كل دفعة لا تتجاوز الميزانية أبدًا، والنص الأكبر من الميزانية كلها
يُرفض صراحةً بدل تقطيعه صامتًا يفسد المعنى. الحساب بالكلمات (تقريب معلن
بديل عن عدّاد رموز ثقيل) وكل قرار حتمي قابل للفحص.

Design:
- word_count: عدّ كلمات بتطبيع مسافات صريح؛
- plan_batches(payloads, budget): دفعات بترتيب الإدخال (استقرار قبل
  الحشو الأمثل — موثق كخيار تصميم)، ونص وحيد أكبر من الميزانية يرفع
  خطأ payload_over_budget بلا قص صامت؛
- الملخص: عدد الدفعات، الكلمات لكل دفعة، الهدر الدقيق؛
- render_plan: تقرير عربي حتمي.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# حدود صارمة.
_MAX_PAYLOADS = 500
_MAX_BUDGET = 100_000
_MAX_TEXT = 200_000
_WHITESPACE = re.compile(r"\s+")


class BudgetError(ValueError):
    """خطأ تخطيط ميزانية الرموز: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def word_count(text: str) -> int:
    """عدد الكلمات بتطبيع مسافات صريح (النص الفارغ = صفر)."""
    if not isinstance(text, str):
        raise BudgetError("text_invalid", "النص يجب أن يكون نصًا")
    if len(text) > _MAX_TEXT:
        raise BudgetError("text_too_long", "النص أطول من السقف: " + str(_MAX_TEXT))
    stripped = _WHITESPACE.sub(" ", text).strip()
    return len(stripped.split(" ")) if stripped else 0


@dataclass(frozen=True)
class Batch:
    """دفعة واحدة: فهارس النصوص فيها + وزنها الحقيقي بالكلمات."""

    indices: tuple[int, ...]
    words: int


@dataclass(frozen=True)
class BatchPlan:
    """خطة تجميع كاملة: دفعات مرتبة + أوزان + هدر دقيق."""

    batches: tuple[Batch, ...]
    total_words: int
    budget: int

    @property
    def wasted_capacity(self) -> int:
        """مجموع الميزانية غير المستغلة عبر الدفعات (حساب دقيق)."""
        return len(self.batches) * self.budget - self.total_words


def plan_batches(payloads: list[str], budget: int) -> BatchPlan:
    """يجمع النصوص بترتيبها في دفعات تحت الميزانية؛ الفائض وحده يُرفض."""
    if not isinstance(payloads, list):
        raise BudgetError("payloads_invalid", "النصوص يجب أن تكون قائمة")
    if len(payloads) > _MAX_PAYLOADS:
        raise BudgetError("too_many_payloads", "عدد النصوص يتجاوز السقف: " + str(_MAX_PAYLOADS))
    if not isinstance(budget, int) or isinstance(budget, bool) or budget < 1 or budget > _MAX_BUDGET:
        raise BudgetError("budget_invalid", "الميزانية عدد صحيح بين 1 و " + str(_MAX_BUDGET))
    counts = [word_count(text) for text in payloads]
    for index, count in enumerate(counts):
        if count > budget:
            raise BudgetError(
                "payload_over_budget",
                "النص رقم " + str(index) + " وحده يتجاوز الميزانية: " + str(count) + " > " + str(budget),
            )
    batches: list[Batch] = []
    current_indices: list[int] = []
    current_words = 0
    for index, count in enumerate(counts):
        would_be = current_words + count
        if current_indices and would_be > budget:
            batches.append(Batch(indices=tuple(current_indices), words=current_words))
            current_indices = []
            current_words = 0
        current_indices.append(index)
        current_words += count
    if current_indices:
        batches.append(Batch(indices=tuple(current_indices), words=current_words))
    return BatchPlan(batches=tuple(batches), total_words=sum(counts), budget=budget)


def render_plan(plan: BatchPlan) -> str:
    """يرندر الخطة عربيًا بشكل حتمي: كل دفعة بسطر."""
    if not isinstance(plan, BatchPlan):
        raise BudgetError("plan_invalid", "المُرندَر يتطلب BatchPlan")
    lines = [
        "خطة الدفعات — دفعات: " + str(len(plan.batches))
        + " | كلمات: " + str(plan.total_words)
        + " | الميزانية: " + str(plan.budget)
        + " | هدر: " + str(plan.wasted_capacity)
    ]
    for number, batch in enumerate(plan.batches, start=1):
        lines.append(
            "- دفعة " + str(number) + ": نصوص " + str(len(batch.indices))
            + " | كلمات " + str(batch.words)
        )
    return "\n".join(lines)


__all__ = [
    "BudgetError",
    "Batch",
    "BatchPlan",
    "word_count",
    "plan_batches",
    "render_plan",
]
