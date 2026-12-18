"""luna_weekly_review — المراجعة الأسبوعية.

ملخص الأسبوع عبر مقاييس متعددة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

METRICS = ["sleep", "steps", "water", "focus"]


def average_metric(values):
        "متوسط مقياس."
        if not isinstance(values, list) or not values:
                raise ValueError("values must be non-empty list")
        return round(sum(float(v) for v in values) / len(values), 2)


def week_report(metrics):
        "تقرير الأسبوع."
        if not isinstance(metrics, dict):
                raise ValueError("metrics must be dict")
        report = {}
        for metric in METRICS:
                if metric not in metrics:
                        raise KeyError("missing metric: " + metric)
                report[metric] = average_metric(metrics[metric])
        return report


def overall_score(report, targets):
        "درجة الأسبوع الكلية."
        if not isinstance(report, dict) or not isinstance(targets, dict):
                raise ValueError("report and targets must be dict")
        scores = []
        for metric, target in targets.items():
                if metric not in report:
                        raise KeyError("missing report metric: " + metric)
                target = float(target)
                if target <= 0:
                        raise ValueError("target must be positive")
                scores.append(min(report[metric] / target, 1.0))
        if not scores:
                return 0.0
        return round(sum(scores) / len(scores) * 100.0, 1)


def best_metric(report):
        "أفضل مقياس."
        if not isinstance(report, dict) or not report:
                raise ValueError("report must be non-empty dict")
        return max(report.items(), key=lambda pair: pair[1])[0]


def worst_metric(report):
        "أسوأ مقياس."
        if not isinstance(report, dict) or not report:
                raise ValueError("report must be non-empty dict")
        return min(report.items(), key=lambda pair: pair[1])[0]


__all__ = [
    "METRICS", "average_metric", "week_report",
    "overall_score", "best_metric", "worst_metric",
]
