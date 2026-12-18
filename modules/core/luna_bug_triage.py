"""luna_bug_triage — فرز الأخطاء.

تصنيف الأخطاء بالأولوية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

SEVERITY_LEVELS = {1: "critical", 2: "major", 3: "minor", 4: "trivial"}


def validate_severity(level):
        "التحقق من درجة الخطورة."
        level = int(level)
        if level not in SEVERITY_LEVELS:
                raise ValueError("severity must be 1..4")
        return SEVERITY_LEVELS[level]


def triage_priority(severity, users_affected):
        "أولوية الفرز."
        label = validate_severity(severity)
        users_affected = int(users_affected)
        if users_affected < 0:
                raise ValueError("negative users")
        if label == "critical":
            return "p0"
        if label == "major" or users_affected > 1000:
            return "p1"
        if label == "minor":
            return "p2"
        return "p3"


def queue_order(bugs):
        "ترتيب قائمة الفرز."
        if not isinstance(bugs, dict):
                raise ValueError("bugs must be dict")
        order = {"p0": 0, "p1": 1, "p2": 2, "p3": 3}
        entries = []
        for bug, info in bugs.items():
                priority = triage_priority(info["severity"], info["users"])
                entries.append((bug, priority))
        entries.sort(key=lambda p: (order[p[1]], p[0]))
        return entries


def backlog_stats(bugs):
        "إحصاءات الأعمال المتراكمة."
        if not isinstance(bugs, dict):
                raise ValueError("bugs must be dict")
        stats = {level: 0 for level in SEVERITY_LEVELS.values()}
        for info in bugs.values():
                label = validate_severity(info["severity"])
                stats[label] += 1
        return stats


def sla_hours(priority):
        "ساعات الاستجابة المتفق عليها."
        hours = {"p0": 4, "p1": 24, "p2": 72, "p3": 168}
        if priority not in hours:
                raise KeyError("unknown priority")
        return hours[priority]


__all__ = [
    "SEVERITY_LEVELS", "validate_severity", "triage_priority",
    "queue_order", "backlog_stats", "sla_hours",
]
