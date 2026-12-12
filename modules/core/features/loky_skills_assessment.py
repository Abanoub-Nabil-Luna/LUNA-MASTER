# -*- coding: utf-8 -*-
"""LOKY-150 — LOKY Intelligence & Skills Assessment.

مصفوفة مهارات صريحة: مهارة بمستوى إتقان 0..5 يُحتسب من أدلة موثقة
(اختبار ناجح = نقطة، ميزة مدمجة = نقطة) وليس من انطباع. يقارن المستوى
الحالي بملف هدف معلن ويسرد الفجوات والقوة، بتقرير جاهز للعرض.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

LEVEL_NAMES = {
    0: "غير موجود",
    1: "مواصفة فقط",
    2: "بداية",
    3: "شغال محليًا",
    4: "مُختبَر على الجهاز",
    5: "موثوق بإصدار",
}

EVIDENCE_SPEC = "spec"
EVIDENCE_TEST = "test"
EVIDENCE_DEVICE = "device"
EVIDENCE_RELEASE = "release"


@dataclass
class SkillEvidence:
    """دليل واحد لمهارة."""
    kind: str            # spec/test/device/release
    description: str
    loky_ref: Optional[str] = None


@dataclass
class Skill:
    """مهارة واحدة: أدلة ومستوى محسوب."""
    skill_id: str
    name: str
    evidence: List[SkillEvidence] = field(default_factory=list)
    target_level: int = 3       # الهدف الافتراضي المعلن

    def level(self) -> int:
        """المستوى من الأدلة: قاعدة معلنة واحدة، بلا حدس.

        spec = 1، test = 2، device = 4، release = 5. المستوى أعلى دليل،
        لكن device يتطلب وجود test أولًا، وrelease يتطلب device.
        """
        kinds = {e.kind for e in self.evidence}
        if EVIDENCE_RELEASE in kinds and EVIDENCE_DEVICE in kinds and EVIDENCE_TEST in kinds:
            return 5
        if EVIDENCE_DEVICE in kinds and EVIDENCE_TEST in kinds:
            return 4
        if EVIDENCE_TEST in kinds:
            return 2 if EVIDENCE_SPEC in kinds or True else 2
        if EVIDENCE_SPEC in kinds:
            return 1
        return 0


class SkillsAssessment:
    """مقياس المهارات: مهارات + أدلة موثقة + فجوات صريحة."""

    def __init__(self) -> None:
        self._skills: Dict[str, Skill] = {}

    def add_skill(self, skill_id: str, name: str, target_level: int = 3) -> Skill:
        if skill_id in self._skills:
            raise ValueError(f"مهارة مكررة: {skill_id}")
        if not 0 <= target_level <= 5:
            raise ValueError("الهدف بين 0 و5")
        s = Skill(skill_id=skill_id, name=name, target_level=target_level)
        self._skills[skill_id] = s
        return s

    def get(self, skill_id: str) -> Skill:
        if skill_id not in self._skills:
            raise KeyError(f"مهارة غير موجودة: {skill_id}")
        return self._skills[skill_id]

    def add_evidence(self, skill_id: str, kind: str, description: str,
                     loky_ref: Optional[str] = None) -> SkillEvidence:
        """إضافة دليل موثق لمهارة. النوع غير معروف = رفض صريح."""
        if kind not in (EVIDENCE_SPEC, EVIDENCE_TEST, EVIDENCE_DEVICE, EVIDENCE_RELEASE):
            raise ValueError(f"نوع دليل غير معروف: {kind}")
        ev = SkillEvidence(kind=kind, description=description, loky_ref=loky_ref)
        self.get(skill_id).evidence.append(ev)
        return ev

    def gaps(self) -> List[Dict[str, object]]:
        """مهارات مستواها دون الهدف، بالفارق الصريح."""
        out = []
        for sid, s in sorted(self._skills.items()):
            lv = s.level()
            if lv < s.target_level:
                out.append({
                    "skill_id": sid, "name": s.name,
                    "current": lv, "target": s.target_level,
                    "missing": s.target_level - lv,
                    "current_label": LEVEL_NAMES[lv],
                })
        return out

    def strengths(self) -> List[Dict[str, object]]:
        """مهارات عند الهدف أو فوقه."""
        out = []
        for sid, s in sorted(self._skills.items()):
            lv = s.level()
            if lv >= s.target_level:
                out.append({"skill_id": sid, "name": s.name, "level": lv,
                            "label": LEVEL_NAMES[lv]})
        return out

    def overall_score(self) -> float:
        """درجة عامة: متوسط المستويات مقابل الأهداف (0..1)."""
        if not self._skills:
            return 0.0
        ratios = [
            min(s.level() / s.target_level, 1.0) if s.target_level > 0 else 1.0
            for s in self._skills.values()
        ]
        return round(sum(ratios) / len(ratios), 4)

    def report(self) -> Dict[str, object]:
        return {
            "skills": len(self._skills),
            "overall_score": self.overall_score(),
            "gaps": self.gaps(),
            "strengths": self.strengths(),
        }
