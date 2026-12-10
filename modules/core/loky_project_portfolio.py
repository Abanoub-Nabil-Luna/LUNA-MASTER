# -*- coding: utf-8 -*-
"""LOKY-136 — مدير محفظة المشاريع.

إدارة محفظة مشاريع محلية صريحة: مشروع بهدف وجهد متوقع وأولوية،
تخصيص طاقة أسبوعي بمجموع لا يتجاوز السعة، وتحذير صريح عند التحميل
الزائد أو المشاريع المتعثرة (بلا تقدم بعد مدة معلنة). تقرير المحفظة
بأرقام حتمية. لا يقرأ القرص ولا يمس أي نظام شغال.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

PLANNING = "planning"
ACTIVE = "active"
PAUSED = "paused"
DONE = "done"
STATUSES = {PLANNING, ACTIVE, PAUSED, DONE}


@dataclass
class Project:
    """مشروع واحد في المحفظة."""
    project_id: str
    title: str
    goal: str
    weekly_hours: float          # الطاقة المطلوبة أسبوعيًا
    priority: int = 3            # 1 = الأعلى
    status: str = PLANNING
    progress_percent: float = 0.0
    last_progress_ts: Optional[float] = None
    notes: List[str] = field(default_factory=list)


class ProjectPortfolio:
    """مدير المحفظة: مشاريع + طاقة أسبوعية + إنذار تعثر صريح."""

    def __init__(self, weekly_capacity: float, now_fn: Callable[[], float],
                 stall_days: float = 21.0) -> None:
        if weekly_capacity <= 0:
            raise ValueError("السعة الأسبوعية يجب أن تكون موجبة")
        if stall_days <= 0:
            raise ValueError("مدة التعثر يجب أن تكون موجبة")
        self.weekly_capacity = weekly_capacity
        self._now = now_fn
        self.stall_days = stall_days
        self._projects: Dict[str, Project] = {}

    def add(self, project: Project) -> Project:
        if project.project_id in self._projects:
            raise ValueError(f"مشروع مكرر: {project.project_id}")
        if project.weekly_hours < 0:
            raise ValueError("ساعات المشروع لا تكون سالبة")
        self._projects[project.project_id] = project
        return project

    def get(self, project_id: str) -> Project:
        if project_id not in self._projects:
            raise KeyError(f"مشروع غير موجود: {project_id}")
        return self._projects[project_id]

    def set_status(self, project_id: str, status: str) -> Project:
        if status not in STATUSES:
            raise ValueError(f"حالة غير معروفة: {status}")
        p = self.get(project_id)
        p.status = status
        return p

    def update_progress(self, project_id: str, percent: float) -> Project:
        """تحديث نسبة تقدم موثق بطابع زمني (أساس كشف التعثر)."""
        if not 0.0 <= percent <= 100.0:
            raise ValueError("التقدم بين 0 و100")
        p = self.get(project_id)
        p.progress_percent = percent
        p.last_progress_ts = self._now()
        return p

    def allocated_hours(self) -> float:
        """مجموع ساعات المشاريع النشطة فقط."""
        return round(sum(p.weekly_hours for p in self._projects.values() if p.status == ACTIVE), 4)

    def capacity_report(self) -> Dict[str, object]:
        """تقرير الطاقة: محمّل/تحت السعة/فوقها بأرقام صريحة."""
        alloc = self.allocated_hours()
        over = alloc > self.weekly_capacity
        return {
            "capacity": self.weekly_capacity,
            "allocated": alloc,
            "free": round(self.weekly_capacity - alloc, 4),
            "overloaded": over,
            "warning": "تحميل زائد: خفض ساعات أو أوقف مشروعًا" if over else None,
        }

    def stalled_projects(self) -> List[Dict[str, object]]:
        """مشاريع نشطة بلا تقدم موثق منذ مدة التعثر المعلنة."""
        now = self._now()
        out = []
        for pid, p in sorted(self._projects.items()):
            if p.status != ACTIVE:
                continue
            if p.last_progress_ts is None:
                out.append({"project_id": pid, "reason": "لا تقدم موثق إطلاقًا"})
                continue
            idle_days = (now - p.last_progress_ts) / 86400
            if idle_days > self.stall_days:
                out.append({
                    "project_id": pid,
                    "reason": f"بلا تقدم منذ {round(idle_days, 1)} يومًا (الحد {self.stall_days})",
                })
        return out

    def priority_order(self) -> List[str]:
        """ترتيب المشاريع النشطة بالأولوية ثم المعرف."""
        active = [p for p in self._projects.values() if p.status == ACTIVE]
        return [p.project_id for p in sorted(active, key=lambda x: (x.priority, x.project_id))]

    def portfolio_report(self) -> Dict[str, object]:
        """تقرير شامل: أعداد حسب الحالة + طاقة + متعثرة + ترتيب."""
        by_status: Dict[str, int] = {}
        for p in self._projects.values():
            by_status[p.status] = by_status.get(p.status, 0) + 1
        return {
            "total": len(self._projects),
            "by_status": by_status,
            "capacity": self.capacity_report(),
            "stalled": self.stalled_projects(),
            "priority_order": self.priority_order(),
        }
