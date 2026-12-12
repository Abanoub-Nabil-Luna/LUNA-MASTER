# -*- coding: utf-8 -*-
"""LOKY-075 — إدارة فروع التجارب.

شجرة تجارب داخل الذاكرة (لا git ولا قرص): كل تجربة تُنشأ من فرع أب،
تُدار بحالة صريحة (نشطة/مُروَّجة/مُتخلی عنها)، مع قاعدة صريحة واحدة:
لا يُروَّج فرع إلا من حالته النشطة، ولأنشاء التجربة يجب أن يكون الأب
نشطًا أو مُروَّجًا. مهام التنفيذ الفعلية ليست هنا.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

ACTIVE = "active"
PROMOTED = "promoted"
ABANDONED = "abandoned"


@dataclass
class ExperimentBranch:
    """فرع تجربة واحد داخل الشجرة."""
    id: str
    parent: Optional[str]
    name: str
    hypothesis: str = ""
    status: str = ACTIVE
    notes: List[str] = field(default_factory=list)


class ExperimentBranchManager:
    """مدير شجرة التجارب: إنشاء، ترويج، هجر، استعلام. حتمي وصريح بالأخطاء."""

    def __init__(self) -> None:
        self._branches: Dict[str, ExperimentBranch] = {}

    def create(self, branch_id: str, name: str, parent: Optional[str] = None,
               hypothesis: str = "") -> ExperimentBranch:
        """إنشاء فرع. الأب (إن وُجد) يجب أن يكون نشطًا أو مُروَّجًا."""
        if branch_id in self._branches:
            raise ValueError(f"معرّف الفرع مستخدم: {branch_id}")
        if parent is not None:
            if parent not in self._branches:
                raise ValueError(f"الفرع الأب غير موجود: {parent}")
            if self._branches[parent].status == ABANDONED:
                raise ValueError(f"لا يمكن التفرع من فرع مُهجور: {parent}")
        b = ExperimentBranch(id=branch_id, parent=parent, name=name, hypothesis=hypothesis)
        self._branches[branch_id] = b
        return b

    def get(self, branch_id: str) -> ExperimentBranch:
        if branch_id not in self._branches:
            raise KeyError(f"فرع غير موجود: {branch_id}")
        return self._branches[branch_id]

    def promote(self, branch_id: str, note: str = "") -> ExperimentBranch:
        """ترويج فرع نشط (نجحت تجربته). يُغلق أبناءه النشطين تلقائيًا بالهجر."""
        b = self.get(branch_id)
        if b.status != ACTIVE:
            raise ValueError(f"لا يمكن ترويج فرع بحالة {b.status}: {branch_id}")
        b.status = PROMOTED
        if note:
            b.notes.append(note)
        # المنافسون من الأخوات (بنات نفس الأب) صاروا خارج المنافسة: هجر صريح
        for other in self._branches.values():
            if b.parent is not None and other.parent == b.parent \
                    and other.id != branch_id and other.status == ACTIVE:
                other.status = ABANDONED
                other.notes.append("هُجر تلقائيًا عند ترويج الأب")
        return b

    def abandon(self, branch_id: str, reason: str = "") -> ExperimentBranch:
        """هجر فرع نشط بسبب صريح."""
        b = self.get(branch_id)
        if b.status != ACTIVE:
            raise ValueError(f"لا يمكن هجر فرع بحالة {b.status}: {branch_id}")
        b.status = ABANDONED
        if reason:
            b.notes.append(reason)
        return b

    def add_note(self, branch_id: str, note: str) -> None:
        self.get(branch_id).notes.append(note)

    def active(self) -> List[ExperimentBranch]:
        return [b for b in self._branches.values() if b.status == ACTIVE]

    def lineage(self, branch_id: str) -> List[str]:
        """سلسلة الأسلاف من الجذر حتى الفرع (شاملة)."""
        chain: List[str] = []
        cur: Optional[str] = branch_id
        while cur is not None:
            b = self.get(cur)  # يفشل صراحة لو انقطعت السلسلة
            chain.append(cur)
            cur = b.parent
        return list(reversed(chain))

    def path_status_ok(self, branch_id: str) -> bool:
        """هل كل سلسلة أسلاف الفرع سليمة (لا مُهجور فيها)؟"""
        return all(self._branches[i].status != ABANDONED for i in self.lineage(branch_id))

    def stats(self) -> Dict[str, int]:
        out = {ACTIVE: 0, PROMOTED: 0, ABANDONED: 0}
        for b in self._branches.values():
            out[b.status] += 1
        return out
