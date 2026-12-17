# -*- coding: utf-8 -*-
"""قائمة النطاقات المسموحة (S-ADJ) — بوابة نطاقات بقواعد wildcard.

الوكيل لا يزور إلا نطاقات مصرّحة؛ هذه البوابة تطابق نطاقًا ضد
قائمة أنماط (*.example.net، sub.*.org، نطاقات حرفية)، مع قائمة
سوداء تسبق البيضاء — حتمية وبلا I/O وبلا DNS.

العقد:
- النمط: أحرف + نقاط + نجمة واحدة بحد أقصى، والنجمة تطابق مقطعًا واحدًا كاملًا.
- النطاق يُطبّع lowercase ويُرفض إن فيه بروتوكولًا أو مسارًا (نطاق فقط هنا).
- القائمة السوداء تُفحص أولًا — الرفض يعلن النمط الرابض.
- قرار فارغ القوائم ⇒ رفض افتراضي صريح (بلا ثقة صامتة).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

__all__ = ["AllowlistError", "DomainGate", "match_pattern"]


class AllowlistError(ValueError):
    """نمط نطاق غير صالح — رسائل عربية."""


def _validate_domain(domain: str) -> str:
    text = str(domain).strip().lower()
    if not text:
        raise AllowlistError("النطاق مطلوب")
    if "://" in text or "/" in text or "?" in text or ":" in text:
        raise AllowlistError(f"مرّر نطاقًا فقط بلا بروتوكول أو مسار: {text!r}")
    labels = text.split(".")
    if len(labels) < 2 or any(not label for label in labels):
        raise AllowlistError(f"نطاق غير سليم: {text!r}")
    if any("*" in label and label != "*" for label in labels):
        raise AllowlistError(f"نجمة جزئية في مقطع غير مسموحة: {text!r}")
    return text


def _validate_pattern(pattern: str) -> str:
    text = str(pattern).strip().lower()
    if not text:
        raise AllowlistError("النمط مطلوب")
    if "://" in text or "/" in text:
        raise AllowlistError(f"النمط نطاق فقط: {text!r}")
    if text.count("*") > 1:
        raise AllowlistError(f"نجمة واحدة كحد أقصى: {text!r}")
    return text


def match_pattern(pattern: str, domain: str) -> bool:
    """يطابق نمطًا ضد نطاق — النجمة مقطع واحد بالضبط."""
    pattern = _validate_pattern(pattern)
    domain = _validate_domain(domain)
    pattern_labels = pattern.split(".")
    domain_labels = domain.split(".")
    if len(pattern_labels) != len(domain_labels):
        return False
    for p_label, d_label in zip(pattern_labels, domain_labels):
        if p_label == "*":
            continue
        if p_label != d_label:
            return False
    return True


@dataclass(frozen=True)
class DomainGate:
    """بوابة نطاقات: بيضاء + سوداء — السوداء تسبق دائمًا."""

    allowed: tuple = field(default_factory=tuple)
    denied: tuple = field(default_factory=tuple)

    def __post_init__(self) -> None:
        object.__setattr__(self, "allowed",
                           tuple(_validate_pattern(p) for p in self.allowed))
        object.__setattr__(self, "denied",
                           tuple(_validate_pattern(p) for p in self.denied))

    def decide(self, domain: str) -> "dict":
        """قرار وصول: denied يفوز، ثم allowed، وإلا رفض افتراضي."""
        domain = _validate_domain(domain)
        for pattern in self.denied:
            if match_pattern(pattern, domain):
                return {"allowed": False, "reason": "blacklist", "pattern": pattern}
        for pattern in self.allowed:
            if match_pattern(pattern, domain):
                return {"allowed": True, "reason": "allowlist", "pattern": pattern}
        return {"allowed": False, "reason": "default-deny", "pattern": ""}


def gate_from(allowed: Iterable, denied: Iterable = ()) -> DomainGate:
    """يبني بوابة من قوائم — الفارغة تمامًا مرفوضة."""
    gate = DomainGate(allowed=tuple(allowed), denied=tuple(denied))
    if not gate.allowed:
        raise AllowlistError("بوابة بلا قائمة بيضاء = لا وصول أبدًا")
    return gate
