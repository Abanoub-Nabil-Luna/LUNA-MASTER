"""Catalog feature: LOKY-060 (مدير استهلاك الموارد).

سياسة ميزانيات موارد محلية: تقييم مقاييس (CPU/RAM) مقابل ميزانيات معرفة،
بقرار صريح (سليم/تحذير/تجاوز) وإجراءات موصى بها — المقاييس تُحقن من
الخارج (psutil اختياري في الربط لاحقًا)، والمنطق Python خالص مُختبَر.
"""
from __future__ import annotations

FEATURE_ID = "LOKY-060"
FEATURE_NAME = "مدير استهلاك الموارد"

DEFAULT_BUDGETS = {"cpu_percent": 85.0, "ram_percent": 90.0}
REQUIRED_METRICS = ("cpu_percent", "ram_percent")


class ResourceBudgetManager:
    """تقييم صادق: مقياس ناقص = خطأ صريح، لا افتراض ولا ادعاء قياس."""

    def __init__(self, budgets=None):
        self.budgets = {**DEFAULT_BUDGETS, **(budgets or {})}

    def evaluate(self, metrics) -> dict:
        metrics = metrics or {}
        missing = [m for m in REQUIRED_METRICS if m not in metrics]
        if missing:
            return {
                "status": "error_missing_metrics",
                "feature": FEATURE_ID,
                "missing": missing,
            }
        cpu = float(metrics["cpu_percent"])
        ram = float(metrics["ram_percent"])
        breached = []
        for name, value in (("cpu_percent", cpu), ("ram_percent", ram)):
            budget = float(self.budgets[name])
            if value >= budget:
                breached.append(name)
            elif value >= budget * 0.9:
                breached.append("warn:" + name)
        if any(not b.startswith("warn:") for b in breached):
            level = "exceeded"
            actions = ["pause_background_tasks", "notify_user"]
        elif breached:
            level = "warn"
            actions = ["reduce_polling"]
        else:
            level = "ok"
            actions = []
        return {
            "status": "ok",
            "feature": FEATURE_ID,
            "level": level,
            "breached": breached,
            "recommended_actions": actions,
        }


__all__ = ["DEFAULT_BUDGETS", "FEATURE_ID", "FEATURE_NAME", "ResourceBudgetManager"]
