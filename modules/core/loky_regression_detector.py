"""Catalog feature: LOKY-145 (كاشف التراجع في الذكاء).

كشف تراجع جودة الإجابات بمقارنة تشغيلات التقييم المسجلة محليًا (نمط
eval_history.json الحالي): لكل مقياس، آخر تشغيل يُقارن بأفضل تشغيل سابق،
وأي هبوط فوق عتبة معلنة يُسجَّل تراجعًا — بلا شبكة ولا LLM، ومقارنة
حتمية قابلة للاختبار.
"""
from __future__ import annotations

FEATURE_ID = "LOKY-145"
FEATURE_NAME = "كاشف التراجع في الذكاء"


def detect_regressions(history, threshold: float = 0.05) -> dict:
    """history: [{run_id, date, metrics:{name: score}}] — الأقدم أولًا."""
    runs = [r for r in (history or []) if isinstance(r, dict) and r.get("metrics")]
    if len(runs) < 2:
        return {
            "status": "error_insufficient_history",
            "feature": FEATURE_ID,
            "runs": len(runs),
        }
    ordered = sorted(runs, key=lambda r: str(r.get("date", "")))
    latest = ordered[-1]
    previous = ordered[:-1]
    best_prev: dict = {}
    for run in previous:
        for name, score in run["metrics"].items():
            if name not in best_prev or float(score) > float(best_prev[name]):
                best_prev[name] = float(score)
    regressions = []
    improvements = []
    for name, score in latest["metrics"].items():
        score = float(score)
        if name in best_prev:
            drop = best_prev[name] - score
            if drop > threshold:
                regressions.append(
                    {"metric": name, "previous_best": best_prev[name], "current": score, "drop": round(drop, 4)}
                )
            elif score > best_prev[name]:
                improvements.append(
                    {"metric": name, "previous_best": best_prev[name], "current": score, "gain": round(score - best_prev[name], 4)}
                )
    return {
        "status": "ok",
        "feature": FEATURE_ID,
        "latest_run": latest.get("run_id"),
        "regressions": regressions,
        "improvements": improvements,
    }


__all__ = ["FEATURE_ID", "FEATURE_NAME", "detect_regressions"]
