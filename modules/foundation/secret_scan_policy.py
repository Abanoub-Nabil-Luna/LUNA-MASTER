# -*- coding: utf-8 -*-
"""سياسات فحص الأسرار الصادرة (النظام 6) — أنماط وخطط تنقية خالصة.

الحارس الخارجي (outbound_guard) يمنع تسريب بيانات اعتماد؛ هذه الوحدة
تملك *السياسة*: أنماط أسرار معلنة، كشف مطابقات بمواضعها، وخطة تنقية
قابلة للتنفيذ (استبدال أو حجب) — بلا شبكة ولا I/O.

العقد:
- الأنماط معرفة نصيًا مع درجة ثقة لكل نمط — لا سحر ولا قوائم مخفية.
- الكشف يعيد المواضع الصريحة (start, end) — قابل للفحص البشري.
- خطة التنقية: mask (إبقاء ذيل قصير) أو drop (حذف الشطر) — حتمية.
- النص غير النصي يُرفض للفحص — لا تخمين أنواع.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Mapping, Sequence

__all__ = ["SecretRule", "DEFAULT_RULES", "find_secrets", "redact_plan", "apply_plan"]


@dataclass(frozen=True)
class SecretRule:
    """قاعدة سر: اسم + نمط مُجمَّع + إجراء تنقية + طول الذيل المحفوظ."""

    name: str
    pattern: str
    action: str = "mask"
    keep_tail: int = 4

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("اسم قاعدة مطلوب")
        if self.action not in ("mask", "drop"):
            raise ValueError(f"إجراء غير معروف: {self.action}")
        if self.keep_tail < 0:
            raise ValueError("ذيل سالب")
        try:
            re.compile(self.pattern)
        except re.error as exc:
            raise ValueError(f"نمط غير صالح في {self.name}: {exc}") from exc


DEFAULT_RULES: tuple = (
    SecretRule(name="openai_key", pattern=r"sk-[A-Za-z0-9]{20,}"),
    SecretRule(name="github_pat", pattern=r"ghp_[A-Za-z0-9]{30,}"),
    SecretRule(name="aws_access_key", pattern=r"AKIA[0-9A-Z]{16}"),
    SecretRule(name="bearer_header", pattern=r"(?i)bearer\s+[a-z0-9._-]{20,}"),
    SecretRule(name="private_key_block", pattern=r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    SecretRule(name="windows_dpapi_blob", pattern=r"dpapi:blob:[A-Fa-f0-9]{40,}"),
)


def _overlaps(a: tuple, b: tuple) -> bool:
    return not (a[1] <= b[0] or b[1] <= a[0])


def find_secrets(text: str, rules: Sequence[SecretRule] = DEFAULT_RULES) -> list:
    """يكشف الأسرار بمواضعها — أطول مطابقة يفوز عند التداخل.

    الترتيب: بالموقع ثم بالطول تنازليًا — نفس النص يعطي نفس التقرير.
    """
    if not isinstance(text, str):
        raise ValueError("الفحص للنصوص فقط")
    found: list = []
    for rule in rules:
        if not isinstance(rule, SecretRule):
            continue
        for match in re.finditer(rule.pattern, text):
            found.append({
                "rule": rule.name,
                "start": match.start(),
                "end": match.end(),
                "length": match.end() - match.start(),
                "action": rule.action,
                "keep_tail": rule.keep_tail,
            })
    found.sort(key=lambda hit: (hit["start"], -hit["length"]))
    deduped: list = []
    for hit in found:
        span = (hit["start"], hit["end"])
        if any(_overlaps(span, (prev["start"], prev["end"])) for prev in deduped):
            continue
        deduped.append(hit)
    return deduped


def redact_plan(text: str, rules: Sequence[SecretRule] = DEFAULT_RULES) -> dict:
    """خطة تنقية كاملة: مطابقات + عدد + نص معاينة آمن (بلا السر نفسه)."""
    hits = find_secrets(text, rules)
    preview = text
    for hit in reversed(hits):
        secret = text[hit["start"]:hit["end"]]
        preview = preview[:hit["start"]] + ("*" * min(len(secret), 8)) + preview[hit["end"]:]
    return {
        "matches": hits,
        "count": len(hits),
        "safe_preview": preview,
        "rules_used": [rule.name for rule in rules],
    }


def apply_plan(text: str, plan: Mapping) -> str:
    """ينفذ خطة التنقية حرفيًا — إخراج جاهز للإرسال الآمن.

    mask يحفظ ذيلًا قصيرًا (keep_tail) ويعمّم الباقي بنجوم؛ drop يحذف
    المقطع كاملًا. التنفيذ من الآخر للأمام حتى لا تنزاح المواضع.
    """
    out = text
    for hit in reversed(list(plan.get("matches", []))):
        start, end = int(hit["start"]), int(hit["end"])
        secret = out[start:end]
        if hit.get("action") == "drop":
            replacement = ""
        else:
            keep = min(int(hit.get("keep_tail", 4)), max(0, len(secret) - 1))
            replacement = "*" * max(1, len(secret) - keep) + secret[len(secret) - keep:]
        out = out[:start] + replacement + out[end:]
    return out
