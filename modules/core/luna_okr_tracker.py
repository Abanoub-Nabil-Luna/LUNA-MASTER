"""luna_okr_tracker — متتبع الأهداف والنتائج.

تتبع تقدم OKR. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def key_progress(current, target):
        "تقدم النتيجة الرئيسية."
        current = float(current)
        target = float(target)
        if target == 0:
                raise ValueError("target cannot be zero")
        return round(max(min(current / target * 100.0, 100.0), 0.0), 1)


def objective_progress(keys):
        "تقدم الهدف من مفاتيحه."
        if not isinstance(keys, list) or not keys:
                raise ValueError("keys must be non-empty list")
        return round(sum(keys) / len(keys), 1)


def objective_status(progress):
        "حالة الهدف."
        progress = float(progress)
        if progress < 0 or progress > 100:
                raise ValueError("progress must be 0..100")
        if progress >= 70:
            return "on_track"
        if progress >= 40:
            return "at_risk"
        return "behind"


def quarter_report(objectives):
        "تقرير الربع."
        if not isinstance(objectives, dict) or not objectives:
                raise ValueError("objectives must be non-empty dict")
        report = {}
        for name, progress in objectives.items():
                report[name] = {
                    "progress": progress,
                    "status": objective_status(progress),
                }
        return report


def average_quarter(report):
        "متوسط الربع."
        if not isinstance(report, dict) or not report:
                raise ValueError("report must be non-empty dict")
        total = sum(float(v["progress"]) for v in report.values())
        return round(total / len(report), 1)


__all__ = [
    "key_progress", "objective_progress", "objective_status",
    "quarter_report", "average_quarter",
]
