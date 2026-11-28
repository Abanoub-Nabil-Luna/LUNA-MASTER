"""Small, dependency-free governance primitives for LUNA AI Company OS.

These primitives do not execute external actions. They describe work and enforce
explicit CEO approval for sensitive operations before an executor is attached.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

class Risk(str, Enum):
    LOW = "low"
    SENSITIVE = "sensitive"
    DESTRUCTIVE = "destructive"
    FINANCIAL = "financial"

@dataclass(frozen=True)
class ApprovalRequest:
    action: str
    requested_by: str
    risk: Risk
    details: str = ""
    request_id: str = field(default_factory=lambda: str(uuid4()))
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    approved_by: str | None = None

    @property
    def requires_ceo(self) -> bool:
        return self.risk in {Risk.SENSITIVE, Risk.DESTRUCTIVE, Risk.FINANCIAL}

    def approve(self, actor: str) -> "ApprovalRequest":
        if actor.strip().casefold() != "ceo":
            raise PermissionError("Only the CEO can approve this action.")
        return ApprovalRequest(self.action, self.requested_by, self.risk, self.details,
                               self.request_id, self.created_at, "CEO")

@dataclass(frozen=True)
class Department:
    key: str
    name: str
    purpose: str

DEPARTMENTS = (
    Department("executive", "الإدارة التنفيذية", "التخطيط والقرارات ومتابعة الأداء"),
    Department("engineering", "الهندسة والتطوير", "بناء المنتجات وصيانتها"),
    Department("design", "التصميم وتجربة المستخدم", "الواجهات والهوية وسهولة الاستخدام"),
    Department("qa", "الجودة والاختبار", "التحقق والاختبارات ومنع regressions"),
    Department("security", "الأمن", "مراجعة المخاطر والصلاحيات والبيانات"),
    Department("research", "البحث والتحليل", "جمع الأدلة وتحليل الخيارات"),
    Department("support", "خدمة العملاء", "دعم العملاء ومتابعة المشكلات"),
    Department("marketing", "التسويق", "المحتوى والنمو والتواصل"),
    Department("finance", "المالية", "التكاليف والميزانيات والتقارير"),
    Department("operations", "العمليات", "التشغيل والتوثيق وإدارة المهام"),
)
