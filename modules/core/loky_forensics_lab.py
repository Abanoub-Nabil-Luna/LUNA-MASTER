# -*- coding: utf-8 -*-
"""LOKY-129 — مختبر التحقيق الرقمي (تحليل خالص على بيانات مُمررة).

لا يفحص القرص ولا يجمع شيئًا خفيًا: يعمل على الأدلة التي يمررها
المتصل صراحة فقط. يقدم ثلاث أدوات موثقة:
(1) خط زمني مُعاد بناؤه من أحداث مختومة،
(2) تحقق سلامة ببصمات SHA-256 (هل تغير ملف/نص بعد الالتقاط؟)،
(3) سلسلة عهدة (chain of custody): من لمس الدليل ومتى وبأي غرض.
القرار والتفسير للإنسان: الأداة تسرد الحقائق لا الاستنتاجات.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple


@dataclass
class ForensicEvent:
    """حدث مختوم زمنيًا في خط التحقيق."""
    ts: float
    actor: str
    description: str


@dataclass
class CustodyRecord:
    """سجل عهدة واحد: دليل انتقل لمسؤولية من، ومتى ولماذا."""
    ts: float
    evidence_id: str
    from_actor: str
    to_actor: str
    purpose: str


class ForensicsLab:
    """مختبر التحقيق: خط زمني + سلامة بصمات + عهدة. صفر جمع خفي."""

    def __init__(self, now_fn: Optional[Callable[[], float]] = None) -> None:
        self._now = now_fn
        self._events: List[ForensicEvent] = []
        self._custody: List[CustodyRecord] = []
        self._baselines: Dict[str, str] = {}   # evidence_id → sha256

    # ---------- الخط الزمني ----------

    def add_event(self, ts: Optional[float], actor: str, description: str) -> ForensicEvent:
        t = ts if ts is not None else (self._now() if self._now else None)
        if t is None:
            raise RuntimeError("لا طابع زمني ولا ساعة متاحة")
        ev = ForensicEvent(ts=t, actor=actor, description=description)
        self._events.append(ev)
        self._events.sort(key=lambda e: e.ts)
        return ev

    def timeline(self) -> List[Dict[str, object]]:
        """الأحداث بترتيب زمني صارم."""
        return [
            {"ts": e.ts, "actor": e.actor, "description": e.description}
            for e in self._events
        ]

    def actors_involved(self) -> List[str]:
        return sorted({e.actor for e in self._events})

    # ---------- السلامة ----------

    @staticmethod
    def digest(content: str) -> str:
        return hashlib.sha256(content.encode("utf-8")).hexdigest()

    def seal_evidence(self, evidence_id: str, content: str) -> str:
        """ختم دليل بأول بصمة له (خط الأساس). إعادة الختم = خطأ صريح."""
        if evidence_id in self._baselines:
            raise ValueError(f"الدليل مختوم مسبقًا: {evidence_id}")
        d = self.digest(content)
        self._baselines[evidence_id] = d
        return d

    def verify_integrity(self, evidence_id: str, current_content: str) -> Dict[str, object]:
        """مقارنة المحتوى الحالي بالبصمة الأصلية: سليم أو تغيّر."""
        if evidence_id not in self._baselines:
            raise KeyError(f"الدليل غير مختوم: {evidence_id}")
        current = self.digest(current_content)
        intact = current == self._baselines[evidence_id]
        return {
            "evidence_id": evidence_id,
            "intact": intact,
            "baseline_sha256": self._baselines[evidence_id],
            "current_sha256": current,
        }

    # ---------- سلسلة العهدة ----------

    def transfer(self, evidence_id: str, from_actor: str, to_actor: str,
                 purpose: str, ts: Optional[float] = None) -> CustodyRecord:
        """نقل عهدة: الدليل يجب أن يكون مختومًا أولًا، والغرض إلزامي."""
        if evidence_id not in self._baselines:
            raise ValueError("لا عهدة على دليل غير مختوم: ختمه أولًا")
        if not purpose.strip():
            raise ValueError("نقل بلا غرض موثق مرفوض")
        t = ts if ts is not None else (self._now() if self._now else None)
        if t is None:
            raise RuntimeError("لا طابع زمني ولا ساعة متاحة")
        rec = CustodyRecord(ts=t, evidence_id=evidence_id,
                            from_actor=from_actor, to_actor=to_actor, purpose=purpose)
        self._custody.append(rec)
        self._custody.sort(key=lambda c: c.ts)
        return rec

    def custody_chain(self, evidence_id: str) -> List[Dict[str, object]]:
        """سلسلة عهدة دليل واحد بترتيب زمني، مع كسر السلسلة إن وُجد."""
        chain = [
            {"ts": c.ts, "from": c.from_actor, "to": c.to_actor, "purpose": c.purpose}
            for c in self._custody if c.evidence_id == evidence_id
        ]
        breaks: List[str] = []
        for a, b in zip(chain, chain[1:]):
            if a["to"] != b["from"]:
                breaks.append(f"كسر بين {a['to']} و{b['from']}")
        if chain:
            out = list(chain)
            if breaks:
                out.append({"chain_breaks": breaks})
            return out
        return []

    def investigation_report(self) -> Dict[str, object]:
        """تقرير تجميعي: أعداد صريحة + خط زمني + عهدة. بلا استنتاجات."""
        return {
            "events": len(self._events),
            "sealed_evidence": sorted(self._baselines),
            "custody_transfers": len(self._custody),
            "timeline": self.timeline(),
            "note": "الأداة تسرد الحقائق فقط؛ الاستنتاج مسؤولية المراجع البشري",
        }
