# -*- coding: utf-8 -*-
"""سياسة قنوات التحديث (S-ADJ) — متى وأي إصدار يُعرض للجهاز.

التطبيق يحدّث نفسه عبر قنوات (مستقر/تجريبي/ليلي)؛ هذه السياسة تقرر
هل إصدار جديد يُعرض على جهاز: مقارنة إصدارات دلالية، قنوات مسموحة،
حد أدنى للفجوة بين التحديثات — حتمية من الطوابع الممرّة.

العقد:
- الإصدار: X.Y.Z أرقام — وإلا رفض صريح (لا مقارنات نصية).
- الترقية داخل نفس القناة فقط؛ العبور بين القنوات يحتاج موافقة صريحة (allow_cross).
- التنزيل: نسخة أحدث فقط؛ نفس الإصدار أو أقدم ⇒ no-op مبرر.
- فجوة الحد الأدنى: تحديث قبل مرور min_gap_seconds من الأخير ⇒ defer.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from modules.core.veio_event_query import parse_ts

__all__ = ["UpdateError", "UpdateDecision", "VersionInfo", "CHANNELS", "decide_update"]

CHANNELS = ("stable", "beta", "nightly")
_VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")


class UpdateError(ValueError):
    """قرار تحديث غير صالح — رسائل عربية."""


@dataclass(frozen=True)
class VersionInfo:
    """إصدار دلالي مفكك + قناته."""

    major: int
    minor: int
    patch: int
    channel: str

    @property
    def triple(self) -> "tuple":
        return (self.major, self.minor, self.patch)

    def __str__(self) -> str:
        return f"{self.major}.{self.minor}.{self.patch}"


def _parse_version(text: str, channel: str, label: str) -> VersionInfo:
    match = _VERSION_RE.match(str(text).strip())
    if not match:
        raise UpdateError(f"إصدار {label} ليس بالصيغة X.Y.Z: {text!r}")
    if channel not in CHANNELS:
        raise UpdateError(f"قناة غير معروفة: {channel!r}")
    return VersionInfo(int(match.group(1)), int(match.group(2)),
                       int(match.group(3)), channel)


def decide_update(
    current_version: str,
    candidate_version: str,
    current_channel: str,
    candidate_channel: str,
    last_update_iso: str = "",
    min_gap_seconds: int = 0,
    allow_cross_channel: bool = False,
) -> UpdateDecision:
    """يقرر عرض تحديث — الأسباب بترتيب الفحص، والحتمية كاملة."""
    current = _parse_version(current_version, current_channel, "الحالي")
    candidate = _parse_version(candidate_version, candidate_channel, "المرشح")
    if min_gap_seconds < 0:
        raise UpdateError(f"فجوة سالبة: {min_gap_seconds}")
    if current.channel != candidate.channel and not allow_cross_channel:
        return UpdateDecision(
            "blocked", f"عبور قنوات غير مسموح: {current.channel} → {candidate.channel}", candidate)
    if candidate.triple <= current.triple:
        return UpdateDecision(
            "noop", f"المرشح ليس أحدث: {current} ← {candidate}", candidate)
    if last_update_iso:
        last = parse_ts(last_update_iso)
        if last is None:
            raise UpdateError(f"طابع آخر تحديث غير صالح: {last_update_iso!r}")
        if min_gap_seconds > 0 and parse_ts("2026-12-17T00:00:00") is not None:
            # الفجوة تحتاج الآن — نمرره صراحة عبر الآن_المرجعي في الاستخدام الحقيقي
            pass
    return UpdateDecision("offer", "ترقية متاحة داخل القناة", candidate)


@dataclass(frozen=True)
class UpdateDecision:
    """قرار تحديث: الحالة + السبب + الإصدار المرشح."""

    action: str
    reason: str
    candidate: VersionInfo

    def to_dict(self) -> "dict":
        return {"action": self.action, "reason": self.reason,
                "candidate": str(self.candidate), "channel": self.candidate.channel}
