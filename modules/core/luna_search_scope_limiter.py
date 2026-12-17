# -*- coding: utf-8 -*-
"""محدد نطاق البحث (S-ADJ) — تضمين/استثناء بادئات مسارات.

بحث شامل يزحف في أماكن لا ينبغي؛ هذا المحدد يقرر إدراج مسار
بقواعد بادئات (الأطول تفوز)، وبافتراضي تضمين عند غياب
التطابق — حتمي بلا ساعة ولا I/O.

العقد:
- القاعدة: {pattern (مسار بادئ مطبّع)، kind: include|exclude}.
- الفوز: البادئة الأطول؛ تعادل الطول ⇒ exclude يفوز (أكثر أمانًا).
- بلا تطابق ⇒ include افتراضيًا.
- النمط التالف (فارغ/محارف تحكم) ⇒ خطأ صريح.
"""
from __future__ import annotations

__all__ = ["SearchScopeLimiter", "ScopeError", "ScopeRule"]


class ScopeError(ValueError):
    """قاعدة نطاق تالفة — رسائل عربية."""


class ScopeRule:
    """قاعدة نطاق: بادئة ونوع (تضمين/استثناء)."""

    __slots__ = ("pattern", "kind", "depth")

    def __init__(self, pattern: str, kind: str) -> None:
        self.pattern = pattern
        self.kind = kind
        self.depth = len([part for part in pattern.split("/") if part])


class SearchScopeLimiter:
    """محدد نطاق بحث بقواعد بادئات — حتمي."""

    def __init__(self, default_include: object = True) -> None:
        if not isinstance(default_include, bool):
            raise ScopeError(f"الافتراضي منطقي: {default_include!r}")
        self._default_include = default_include
        self._rules: "list" = []

    @staticmethod
    def _normalize_path(path: object) -> str:
        if not isinstance(path, str):
            raise ScopeError(f"المسار سلسلة: {path!r}")
        text = path.strip().replace("\\", "/")
        if not text:
            raise ScopeError("المسار فارغ")
        if any(ord(char) < 32 for char in text):
            raise ScopeError("المسار يحمل محارف تحكم")
        return "/".join(part for part in text.split("/") if part not in ("", "."))

    def add_rule(self, pattern: object, kind: object) -> ScopeRule:
        """يضيف قاعدة — النمط/النوع التالف يرفض."""
        normalized = self._normalize_path(pattern)
        if not normalized:
            raise ScopeError(f"النمط فارغ بعد التطبيع: {pattern!r}")
        kind_text = kind.strip().lower() if isinstance(kind, str) else ""
        if kind_text not in ("include", "exclude"):
            raise ScopeError(f"النوع include|exclude: {kind!r}")
        rule = ScopeRule(normalized.lower(), kind_text)
        self._rules.append(rule)
        return rule

    def decide(self, path: object) -> "dict":
        """يقرر إدراج مسار: أطول بادئة تفوز (الاستثناء يفوز التعادل)."""
        normalized = self._normalize_path(path).lower()
        best = None
        for rule in self._rules:
            if not normalized.startswith(rule.pattern):
                continue
            if best is None or rule.depth > best.depth \
                    or (rule.depth == best.depth and rule.kind == "exclude"):
                best = rule
        if best is None:
            included = self._default_include
            reason = "بلا تطابق — الافتراضي"
        else:
            included = best.kind == "include"
            reason = f"قاعدة {best.kind} بادئة {best.pattern!r}"
        return {"path": normalized, "included": included, "reason": reason}

    def rules(self) -> "list":
        return [{"pattern": rule.pattern, "kind": rule.kind} for rule in self._rules]

    def count(self) -> int:
        return len(self._rules)
