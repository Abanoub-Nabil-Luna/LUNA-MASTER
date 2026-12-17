# -*- coding: utf-8 -*-
"""تحقق سلامة بيانات الرفيق المحلية (قرارات فقط).

من جدولين (بنود + مراجع) يقرر: مراجع ميتة، بنود يتيمة،
عدّادات، وقرار «قاعدة سليمة» بحد تحمل صفر للمراجع الميتة
الحرجة. بلا I/O — مدخلات مُمررة فقط.
"""

from __future__ import annotations

from dataclasses import dataclass, field

CRITICAL_KINDS = frozenset({"signature_key", "device_secret"})


@dataclass
class IntegrityReport:
    """تقرير سلامة: مراجع ميتة، بنود يتيمة، عدّادات، قرار."""

    dead_refs: list[str] = field(default_factory=list)
    orphans: list[str] = field(default_factory=list)
    items_total: int = 0
    refs_total: int = 0

    @property
    def healthy(self) -> bool:
        # سلامة: لا مراجع ميتة حرجة، والبنود اليتيمة مسموحة (تنظيف لاحق)
        return not any(r[1] in CRITICAL_KINDS for r in self.dead_refs)

    def summary(self) -> str:
        if self.healthy:
            return "القاعدة سليمة — بنود: %d، مراجع: %d، يتيمة: %d" % (
                self.items_total, self.refs_total, len(self.orphans))
        return "قاعدة متضررة — مراجع حرجة ميتة: %d" % len(self.dead_refs)


def check_integrity(
    items: dict[str, str],          # item_id -> kind
    refs: dict[str, str],           # ref_id -> item_id مشرَف إليه
    ref_kinds: dict[str, str] | None = None,  # ref_id -> نوع المرجع (للحرج)
) -> IntegrityReport:
    """فحص: مرجع ميت = يشير لبند غير موجود. بند يتيم = لا يشير إليه أحد."""
    report = IntegrityReport(items_total=len(items), refs_total=len(refs))
    ref_kinds = ref_kinds or {}
    for rid, target in refs.items():
        if target not in items:
            report.dead_refs.append((rid, ref_kinds.get(rid, "normal")))  # type: ignore[arg-type]
    referenced = set(refs.values())
    report.orphans = sorted(set(items) - referenced)
    report.dead_refs.sort()  # type: ignore[arg-type]
    return report
