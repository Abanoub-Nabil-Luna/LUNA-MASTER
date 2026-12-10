# -*- coding: utf-8 -*-
"""LOKY-076 — إثبات إنجاز المهام بالأدلة.

سجل أدلة صارم: المهمة لا تُعلن "منجزة" إلا بمعايير إنجاز معلنة مسبقًا،
وكل معيار يحتاج دليلًا مرفقًا (بصمة محتوى اختيارية للتحقق لاحقًا).
يمنع التصريح بالإنجاز قبل اكتمال الأدلة، ويصدر تقرير إثبات قابلًا للمراجعة.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class EvidenceItem:
    """دليل واحد لمعيار إنجاز: وصف + محتوى اختياري ببصمة SHA-256."""
    criterion: str
    description: str
    content: Optional[str] = None
    content_sha256: Optional[str] = None
    provided_at_step: int = 0


@dataclass
class TaskProof:
    """مهمة بمعايير إنجاز معلنة وأدلة مرفقة."""
    task_id: str
    title: str
    criteria: List[str]
    evidence: List[EvidenceItem] = field(default_factory=list)
    declared_complete: bool = False

    def met_criteria(self) -> List[str]:
        return sorted({e.criterion for e in self.evidence})


class EvidenceLedger:
    """دفتر الأدلة: إنشاء مهام بمعايير، إرفاق أدلة، إثبات إنجاز مُتحقق."""

    def __init__(self) -> None:
        self._tasks: Dict[str, TaskProof] = {}
        self._step = 0

    def _next_step(self) -> int:
        self._step += 1
        return self._step

    def register_task(self, task_id: str, title: str, criteria: List[str]) -> TaskProof:
        """تسجيل مهمة بمعايير إنجاز. لا معايير = رفض صريح."""
        if not criteria:
            raise ValueError("المهمة بلا معايير إنجاز مرفوضة: لا يمكن إثبات إنجازها لاحقًا")
        if task_id in self._tasks:
            raise ValueError(f"معرّف المهمة مستخدم: {task_id}")
        t = TaskProof(task_id=task_id, title=title, criteria=list(criteria))
        self._tasks[task_id] = t
        return t

    def attach_evidence(self, task_id: str, criterion: str, description: str,
                        content: Optional[str] = None) -> EvidenceItem:
        """إرفاق دليل لمعيار معلن. البصمة تُحسب هنا من المحتوى نفسه."""
        t = self._get(task_id)
        if criterion not in t.criteria:
            raise ValueError(f"معيار غير معلن لهذه المهمة: {criterion}. المعلنة: {t.criteria}")
        sha = None
        if content is not None:
            sha = hashlib.sha256(content.encode("utf-8")).hexdigest()
        item = EvidenceItem(
            criterion=criterion, description=description, content=content,
            content_sha256=sha, provided_at_step=self._next_step(),
        )
        t.evidence.append(item)
        return item

    def is_complete(self, task_id: str) -> bool:
        """هل كل المعايير عليها دليل؟ (بدون تصريح إنجاز بعد)."""
        return set(self._get(task_id).met_criteria()) == set(self._get(task_id).criteria)

    def declare_complete(self, task_id: str) -> Dict[str, object]:
        """تصريح الإنجاز: يُرفض صراحة إن نقص أي معيار. يرجع تقرير الإثبات."""
        t = self._get(task_id)
        missing = [c for c in t.criteria if c not in t.met_criteria()]
        if missing:
            raise ValueError(f"لا يمكن تصريح الإنجاز: معايير بلا دليل: {missing}")
        if t.declared_complete:
            raise ValueError("المهمة مصرَّح بإنجازها مسبقًا")
        t.declared_complete = True
        return self.proof_report(task_id)

    def proof_report(self, task_id: str) -> Dict[str, object]:
        """تقرير إثبات: كل معيار ودليله وبصمته، جاهز للمراجعة الخارجية."""
        t = self._get(task_id)
        by_criterion: Dict[str, List[Dict[str, object]]] = {}
        for e in t.evidence:
            by_criterion.setdefault(e.criterion, []).append({
                "description": e.description,
                "sha256": e.content_sha256,
                "step": e.provided_at_step,
            })
        return {
            "task_id": t.task_id,
            "title": t.title,
            "criteria": t.criteria,
            "evidence_by_criterion": by_criterion,
            "complete": t.declared_complete,
        }

    def verify_evidence(self, task_id: str, index: int, content: str) -> bool:
        """إعادة التحقق من دليل ببصمته: هل المحتوى المعاد مطابق للأصل؟"""
        t = self._get(task_id)
        if not 0 <= index < len(t.evidence):
            raise IndexError("رقم دليل خارج النطاق")
        e = t.evidence[index]
        if e.content_sha256 is None:
            raise ValueError("هذا الدليل بلا محتوى ليتحقق منه")
        return hashlib.sha256(content.encode("utf-8")).hexdigest() == e.content_sha256

    def _get(self, task_id: str) -> TaskProof:
        if task_id not in self._tasks:
            raise KeyError(f"مهمة غير موجودة: {task_id}")
        return self._tasks[task_id]
