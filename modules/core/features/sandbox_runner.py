# -*- coding: utf-8 -*-
"""مشغّل الساندبوكس (النظام 1c) — نموذج تنفيذ محدود الخالص.

الساندبوكس يشغّل كودًا مقيدًا؛ هذا النموذج يحاكي سياسة التنفيذ:حدود
وقت وذاكرة، منع عمليات محجوزة، تسمية أوزير جاهز للمنفّذ الحي — يعيد
نتيجة (ok/denied/timeout) مع أسباب، حتميًا وبلا تنفيذ فعلي هنا.

العقد:
- طلب: {code, budget_ms, budget_mb, entry} — الحدود داخل قيم مسموحة.
- منع صامت؟ لا: أي منع يُعلن في denied_reasons برمز معلن.
- الرموز: E_ENTRY_MISSING, E_ENTRY_FORBIDDEN, E_BUDGET, E_BLACKLIST.
- نتيجة ok تحمل أوامر التشغيل الجاهزة: {python, entry, limits}.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

__all__ = [
    "SandboxPolicyError", "SandboxResult", "plan_sandbox_run",
    "BUDGET_MS_RANGE", "BUDGET_MB_RANGE", "BLACKLIST",
]

BUDGET_MS_RANGE = (100, 60_000)
BUDGET_MB_RANGE = (16, 2_048)
BLACKLIST = ("import os", "import subprocess", "import socket", "open(", "__import__", "eval(", "exec(")


class SandboxPolicyError(ValueError):
    """طلب ساندبوكس غير صالح — فشل مبكر برسالة عربية."""


@dataclass(frozen=True)
class SandboxResult:
    """نتيجة تخطيط: الحالة + الأسباب + أوامر التشغيل عند ok."""

    status: str
    reasons: tuple
    commands: tuple

    def to_dict(self) -> dict:
        return {"status": self.status, "reasons": list(self.reasons),
                "commands": list(self.commands)}


def _validate_budgets(budget_ms: int, budget_mb: int) -> list:
    """يتحقق من الحدود ويعيد أسباب التجاوز (فارغة = سليمة)."""
    reasons: list = []
    if not isinstance(budget_ms, int) or isinstance(budget_ms, bool):
        reasons.append("E_BUDGET: budget_ms غير صحيح")
    elif not (BUDGET_MS_RANGE[0] <= budget_ms <= BUDGET_MS_RANGE[1]):
        reasons.append(f"E_BUDGET: budget_ms خارج {BUDGET_MS_RANGE}")
    if not isinstance(budget_mb, int) or isinstance(budget_mb, bool):
        reasons.append("E_BUDGET: budget_mb غير صحيح")
    elif not (BUDGET_MB_RANGE[0] <= budget_mb <= BUDGET_MB_RANGE[1]):
        reasons.append(f"E_BUDGET: budget_mb خارج {BUDGET_MB_RANGE}")
    return reasons


def _validate_entry(entry: str) -> list:
    """يتحقق من نقطة الدخول — مسار نصي داخل sandbox/ بامتداد .py."""
    reasons: list = []
    text = str(entry).strip()
    if not text:
        reasons.append("E_ENTRY_MISSING: نقطة الدخول مطلوبة")
        return reasons
    if "\\" in text or ".." in text or text.startswith("/"):
        reasons.append(f"E_ENTRY_FORBIDDEN: مسار دخول خارجي: {text!r}")
    if not text.startswith("sandbox/"):
        reasons.append(f"E_ENTRY_FORBIDDEN: الدخول داخل sandbox/ فقط: {text!r}")
    if not text.endswith(".py"):
        reasons.append(f"E_ENTRY_FORBIDDEN: نقطة الدخول ملف بايثون: {text!r}")
    return reasons


def _scan_blacklist(code: str) -> list:
    """يمسح الكود عبارات محجوزة — يعيد رموز التجاوز."""
    reasons: list = []
    text = str(code)
    for pattern in BLACKLIST:
        if pattern in text:
            reasons.append(f"E_BLACKLIST: {pattern.strip()}")
    return reasons


def plan_sandbox_run(code: str, entry: str, budget_ms: int = 10_000, budget_mb: int = 256) -> SandboxResult:
    """يخطط تشغيل ساندبوكس: يحقق ثم يبني الأوامر — لا تنفيذ فعلي."""
    if not isinstance(code, str) or not code.strip():
        raise SandboxPolicyError("الكود مطلوب نصًا غير فارغ")
    reasons: list = []
    reasons.extend(_validate_budgets(budget_ms, budget_mb))
    reasons.extend(_validate_entry(entry))
    reasons.extend(_scan_blacklist(code))
    if reasons:
        return SandboxResult(status="denied", reasons=tuple(reasons), commands=())
    commands = (
        f"python {entry}",
        f"limits: ms={budget_ms}, mb={budget_mb}",
    )
    return SandboxResult(status="ok", reasons=(), commands=commands)
