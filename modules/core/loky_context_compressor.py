# -*- coding: utf-8 -*-
"""ضاغط سياق الحوار (النظام 32) — تلخيص خالص بميزانية محارف.

الحوار الطويل يضغط الذاكرة الفورية؛ الضاغط هنا يبني سياقًا مختصرًا
بميزانية محارف صريحة: يبقي آخر الرسائل حرفيًا (الحداثة أهم)، ويضغط
الأقدم إلى سطور موجزة موقعة بأدوارها، ويصرّح بما قُطع — لا اقتطاع صامت.

العقد:
- رسالة: {role: user|luna|system, text}؛ الدور المجهول يُحصى skip.
- الميزانية بالأحرف على الناتج كله؛ التكيف يبدأ من الأقدم.
- الناتج: {context_text, kept_ids, summarized_count, dropped_chars,
  budget} — كل رقم قابل للتحقق من المدخل.
- لا تلخيص لغوي ذكي هنا: ضغط حتمي بأخطار معلنة (سطر لكل رسالة قديمة).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping

__all__ = ["CompressionReport", "compress_context"]

ROLES = ("user", "luna", "system")
ELLIPSIS = "…"


@dataclass(frozen=True)
class CompressionReport:
    """تقرير ضغط: النص النهائي + من بقي + ما ضُغط/قُطع."""

    context_text: str
    kept_ids: tuple
    summarized_count: int
    dropped_count: int
    dropped_chars: int
    budget: int

    @property
    def used_chars(self) -> int:
        return len(self.context_text)


def _clip(text: str, limit: int) -> str:
    """يقص نصًا إلى حد بحرف حذف صريح — لا كسر ولاف نصف كلمة صامت."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[: max(1, limit - 1)] + ELLIPSIS


def _line_for(message: Mapping) -> str:
    role = str(message.get("role", "")).strip().lower()
    text = " ".join(str(message.get("text", "")).split())
    return f"[{role}] {text}"


def compress_context(
    messages: Iterable[Mapping],
    budget: int = 1200,
    recent_keep: int = 6,
    old_line_budget: int = 120,
) -> CompressionReport:
    """يبني سياقًا مضغوطًا: الأحدث حرفيًا، الأقدم سطرًا موجزًا، والزائد مقطوعًا.

    recent_keep من النهاية تبقى حرفيًا (ضمن حصتها)، وما قبلها يُلخص
    بسطر مقصوص إلى old_line_budget؛ ما لا تتسع له الميزانية يُقطع
    من الأقدم أولًا بعدّاد dropped صريح.
    """
    if budget < 80:
        raise ValueError("ميزانية صغيرة جدًا (الحد الأدنى 80)")
    if recent_keep < 0 or old_line_budget < 20:
        raise ValueError("حدود تقسيم غير منطقية")
    valid: list = []
    dropped = 0
    dropped_chars = 0
    for index, message in enumerate(messages):
        if not isinstance(message, Mapping):
            dropped += 1
            continue
        role = str(message.get("role", "")).strip().lower()
        if role not in ROLES:
            dropped += 1
            dropped_chars += len(str(message.get("text", "")))
            continue
        valid.append({"idx": index, "role": role,
                      "text": " ".join(str(message.get("text", "")).split())})
    if not valid:
        return CompressionReport("", (), 0, dropped, dropped_chars, budget)

    keep_ids: list = []
    parts: list = []
    summarized = 0
    tail_start = max(0, len(valid) - recent_keep)
    old_messages = valid[:tail_start]
    recent_messages = valid[tail_start:]

    if old_messages:
        old_lines: list = []
        for message in old_messages:
            old_lines.append(_clip(_line_for(message), old_line_budget))
        block = "\n".join(old_lines)
        parts.append("[سياق أقدم مضغوط]\n" + block)
        summarized = len(old_messages)

    for message in recent_messages:
        parts.append(_clip(_line_for(message), max(40, budget // 2)))
        keep_ids.append(message["idx"])

    text = "\n\n".join(parts)
    while len(text) > budget and parts:
        # الأقدم أولًا: أزل أول كتلة (سياق قديم ثم الأقدم من الحديثة)
        removed = parts.pop(0)
        dropped_chars += len(removed)
        dropped += 1
        text = "\n\n".join(parts) if parts else ""
        if parts and keep_ids:
            keep_ids.pop(0)
    if not parts and summarized > 0 and dropped == 0:
        dropped = 0
    return CompressionReport(
        context_text=text,
        kept_ids=tuple(keep_ids),
        summarized_count=summarized,
        dropped_count=dropped,
        dropped_chars=dropped_chars,
        budget=budget,
    )
