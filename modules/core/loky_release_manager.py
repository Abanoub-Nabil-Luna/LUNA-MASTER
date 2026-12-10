# -*- coding: utf-8 -*-
"""LOKY-140 — مدير الإصدارات الاحترافي.

إدارة إصدارات صريحة بدون git ولا شبكة: إصدار semver مع قواعد bump
معلنة (major/minor/patch)، سجل تغييرات مُجمّع من مدخلات موثقة، وقائمة
جاهزية إلزامية (اختبارات نجحت + تدقيق رخص نظيف) يمنع قطع إصدار قبل
اكتمالها. الأرقام والقواعد كلها محلية وحتمية.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

SEMVER_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
BUMP_MAJOR, BUMP_MINOR, BUMP_PATCH = "major", "minor", "patch"
BUMPS = {BUMP_MAJOR, BUMP_MINOR, BUMP_PATCH}
CHANGE_TYPES = {"feat", "fix", "security", "breaking", "docs"}


@dataclass
class ChangelogEntry:
    """مدخل تغييرات موثق."""
    bump_type: str        # feat/fix/security/breaking/docs
    description: str
    loky_ref: Optional[str] = None   # ربط اختياري بمعرّف ميزة


@dataclass
class Release:
    """إصدار مُقطوع برقمه وسجل تغييراته وجاهزيته."""
    version: str
    entries: List[ChangelogEntry] = field(default_factory=list)
    readiness: Dict[str, bool] = field(default_factory=dict)


class ReleaseManager:
    """مدير الإصدارات: bump صريح + بوابة جاهزية + سجل موثق."""

    def __init__(self) -> None:
        self._current: tuple = (0, 1, 0)   # البداية المتعارف عليها
        self._releases: List[Release] = []
        self._pending: List[ChangelogEntry] = []

    @property
    def current_version(self) -> str:
        return ".".join(map(str, self._current))

    def bump(self, kind: str, reason: str) -> str:
        """ترقية الإصدار الحالي بقاعدة معلنة وسبب موثق."""
        if kind not in BUMPS:
            raise ValueError(f"نوع ترقية غير معروف: {kind}. المعروفة: {sorted(BUMPS)}")
        if not reason.strip():
            raise ValueError("الترقية تتطلب سببًا موثقًا")
        major, minor, patch = self._current
        if kind == BUMP_MAJOR:
            self._current = (major + 1, 0, 0)
        elif kind == BUMP_MINOR:
            self._current = (major, minor + 1, 0)
        else:
            self._current = (major, minor, patch + 1)
        return self.current_version

    def add_changelog(self, bump_type: str, description: str, loky_ref: Optional[str] = None) -> None:
        """إضافة مدخل تغييرات معلق (يُلحق بالإصدار القادم)."""
        if bump_type not in CHANGE_TYPES:
            raise ValueError(f"نوع تغيير غير معروف: {bump_type}. المعروفة: {sorted(CHANGE_TYPES)}")
        if not description.strip():
            raise ValueError("مدخل بلا وصف مرفوض")
        self._pending.append(ChangelogEntry(bump_type, description, loky_ref))

    def set_readiness(self, tests_passed: bool, license_audit_clean: bool,
                      docs_updated: bool = True) -> None:
        """ضبط حالة بوابة الجاهزية (تأتي من نتائج حقيقية، لا من مزاج)."""
        self._readiness = {
            "tests_passed": tests_passed,
            "license_audit_clean": license_audit_clean,
            "docs_updated": docs_updated,
        }

    _readiness: Dict[str, bool] = field(default_factory=dict)

    def cut_release(self, bump_kind: str, reason: str) -> Release:
        """قطع إصدار: يرفض صراحة إذا فشلت بوابة الجاهزية."""
        readiness = getattr(self, "_readiness", {})
        missing = [k for k, v in readiness.items() if not v]
        if missing:
            raise ValueError(f"بوابة الجاهزية فاشلة: {missing}. لا إصدار قبل إصلاحها")
        if not readiness:
            raise ValueError("بوابة الجاهزية لم تُضبط: أبلغ نتائج الاختبارات وتدقيق الرخص أولًا")
        version = self.bump(bump_kind, reason)
        rel = Release(version=version, entries=list(self._pending), readiness=dict(readiness))
        self._releases.append(rel)
        self._pending = []
        return rel

    def changelog_markdown(self, release: Release) -> str:
        """سجل تغييرات نصي جاهز للتوثيق، مرتب حسب النوع."""
        lines = [f"# الإصدار {release.version}", ""]
        by_type: Dict[str, List[str]] = {}
        for e in release.entries:
            ref = f" ({e.loky_ref})" if e.loky_ref else ""
            by_type.setdefault(e.bump_type, []).append(f"- {e.description}{ref}")
        for t in sorted(by_type):
            lines.append(f"## {t}")
            lines.extend(by_type[t])
            lines.append("")
        return "\n".join(lines).strip()

    def history(self) -> List[str]:
        return [r.version for r in self._releases]
