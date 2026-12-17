# -*- coding: utf-8 -*-
"""تقرير صحة محلي — النظام #21 (محلي فقط).

تجميع فحوصات (اتصال، مساحة، حصة، أخطاء حديثة) في درجة
وحالة عربية، بعتبات محصورة وتاريخ فحص. بلا شبكة.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

CHECKS = ("connectivity", "disk", "quota", "errors")


class HealthReportError(ValueError):
    """خطأ تحقق في تقرير الصحة."""


def _score_connectivity(last_ok_ts: int, now_ts: int) -> int:
    """0..2: حسب قدم آخر نجاح."""
    age = now_ts - last_ok_ts
    if age <= 60_000:
        return 2
    if age <= 600_000:
        return 1
    return 0


def _score_errors(recent_errors: int) -> int:
    if recent_errors <= 0:
        return 2
    if recent_errors <= 5:
        return 1
    return 0


def build_health_report(checks: Dict[str, Any], now_ts: int) -> Dict[str, Any]:
    """بناء تقرير: درجة 0..8، حالة عربية، وتفاصيل.

    checks المتوقعة:
      last_ok_ts: int، disk_free_pct: 0..100،
      quota_used_pct: 0..100، recent_errors: int
    """
    if not isinstance(checks, dict):
        raise HealthReportError("فحوصات غير صالحة")
    disk = checks.get("disk_free_pct", 0)
    quota = checks.get("quota_used_pct", 0)
    errors = checks.get("recent_errors", 0)
    last_ok = checks.get("last_ok_ts", 0)
    if not isinstance(disk, (int, float)) or not 0 <= disk <= 100:
        raise HealthReportError("نسبة المساحة 0..100")
    if not isinstance(quota, (int, float)) or not 0 <= quota <= 100:
        raise HealthReportError("نسبة الحصة 0..100")
    if not isinstance(errors, int) or errors < 0:
        raise HealthReportError("عدد أخطاء غير صالح")

    score = _score_connectivity(int(last_ok), int(now_ts))
    disk_score = 2 if disk >= 15 else (1 if disk >= 5 else 0)
    quota_score = 2 if quota <= 80 else (1 if quota <= 95 else 0)
    err_score = _score_errors(errors)
    total = score + disk_score + quota_score + err_score

    if total >= 7:
        status = "سليم"
    elif total >= 4:
        status = "يحتاج انتباه"
    else:
        status = "حرج"

    notes: List[str] = []
    if disk_score < 2:
        notes.append("المساحة منخفضة")
    if quota_score < 2:
        notes.append("الحصة شبه مستنفدة")
    if err_score < 2:
        notes.append("أخطاء حديثة متكررة")
    if score < 2:
        notes.append("الاتصال متقطع")
    if not notes:
        notes.append("لا ملاحظات")

    return {"score": total, "max": 8, "status": status, "notes": notes,
            "checked_ts": int(now_ts)}


def should_show_banner(report: Dict[str, Any]) -> bool:
    """هل نعرض شريط تحذير في الواجهة؟"""
    return report.get("status") in ("يحتاج انتباه", "حرج")
