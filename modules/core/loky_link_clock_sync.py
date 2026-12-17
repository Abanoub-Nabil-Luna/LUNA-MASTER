# -*- coding: utf-8 -*-
"""مزامنة ساعة محلية — النظام #21 (محلي فقط).

تقدير فرق ساعة الجهاز عن مرجع محلي، تصحيح طوابع بلا
تغيير ساعة النظام، ومنع فرق جنوني. حتمي بلا شبكة.
"""

from __future__ import annotations

from typing import Any, Dict

MAX_SANE_DRIFT_MS = 24 * 60 * 60 * 1000  # يوم كامل
SAMPLE_COUNT = 3


class ClockSyncError(ValueError):
    """خطأ تحقق في مزامنة الساعة."""


def estimate_drift(device_ts_ms: Any, reference_ts_ms: Any) -> int:
    """فرق الجهاز عن المرجع: جهاز - مرجع (سالب = جهاز متأخر)."""
    try:
        d = int(device_ts_ms)
        r = int(reference_ts_ms)
    except (TypeError, ValueError):
        raise ClockSyncError("طوابع غير رقمية")
    drift = d - r
    if abs(drift) > MAX_SANE_DRIFT_MS:
        raise ClockSyncError("فرق غير منطقي: أكبر من يوم")
    return drift


def correct_ts(event_ts_ms: int, drift_ms: int) -> int:
    """تصحيح طابع حدث بطرح فرق الساعة (حتمي)."""
    if not isinstance(event_ts_ms, int) or event_ts_ms < 0:
        raise ClockSyncError("طابع حدث غير صالح")
    if abs(drift_ms) > MAX_SANE_DRIFT_MS:
        raise ClockSyncError("فرق غير منطقي")
    return event_ts_ms - drift_ms


def median_drift(samples: Any) -> int:
    """وسيط فرق من عينات (قائمة ثنائيات جهاز/مرجع)."""
    if not isinstance(samples, list) or not samples:
        raise ClockSyncError("عينات فارغة")
    if len(samples) < SAMPLE_COUNT:
        raise ClockSyncError("عينات أقل من المطلوب: " + str(SAMPLE_COUNT))
    drifts = sorted(estimate_drift(d, r) for d, r in samples)
    return drifts[len(drifts) // 2]


def quality_of(drift_ms: int) -> Dict[str, Any]:
    """جودة الساعة عربيًا حسب الفرق المطلق."""
    a = abs(drift_ms)
    if a <= 2_000:
        return {"label": "دقيقة", "needs_fix": False}
    if a <= 60_000:
        return {"label": "مقبولة", "needs_fix": False}
    return {"label": "منحرفة — يلزم تصحيح", "needs_fix": True}
