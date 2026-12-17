# -*- coding: utf-8 -*-
"""سياسة الإشعارات (النظام 21) — قرار خالص: من يُعرض متى وبأي قناة.

مركز الإشعارات على Windows يستقبل الأحداث؛ السياسة هنا تقرر قبل العرض:
قنوات مسموحة، ساعات هدوء، منع التكرار، وتدرج إلحاح — كل القرارات
خالصة والزمن يمرر معلمة، بلا ساعة ولا I/O.

العقد:
- إشعار حدث: {event_id, kind, urgency, title, ts, dedupe_key?}.
- urgency: low | normal | high | critical — العالي يخترق الهدوء.
- ساعات الهدوء بالدقائق من منتصف الليل [from, until) مع لفّ منتصف الليل.
- التكرار: نفس dedupe_key داخل النافذة الزمنية يُكتم (suppressed).
- recent_keys تتحدث عند show فقط — الكتم والانتظار لا يزهران.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping

__all__ = ["URGENCIES", "NotificationPolicy", "policy_decide", "_in_quiet"]

URGENCIES = ("low", "normal", "high", "critical")
MINUTES_PER_DAY = 1440


class PolicyError(ValueError):
    """سياسة غير صالحة."""


@dataclass(frozen=True)
class NotificationPolicy:
    """سياسة عرض: قنوات، ساعات هدوء، نافذة كتم، وأدنى إلحاح يُعرض."""

    channels: tuple = ("desktop",)
    quiet_from: int | None = None
    quiet_until: int | None = None
    quiet_urgency_floor: str = "high"
    dedupe_window_minutes: int = 10
    min_urgency: str = "low"

    def __post_init__(self) -> None:
        if not self.channels or any(c not in ("desktop", "digest", "sound", "toast") for c in self.channels):
            raise PolicyError(f"قنوات غير معروفة: {self.channels!r}")
        if (self.quiet_from is None) != (self.quiet_until is None):
            raise PolicyError("ساعات الهدوء زوجان معًا أو معدومان")
        if self.quiet_from is not None:
            for bound in (self.quiet_from, self.quiet_until):
                if not (0 <= bound < MINUTES_PER_DAY):
                    raise PolicyError("حدود الهدوء داخل اليوم 0..1439")
        if self.quiet_urgency_floor not in URGENCIES or self.min_urgency not in URGENCIES:
            raise PolicyError("إلحاح خارج المقياس")
        if self.dedupe_window_minutes < 0:
            raise PolicyError("نافذة كتم سالبة")


def _urgency_rank(urgency: str) -> int:
    return URGENCIES.index(urgency)


def _in_quiet(minutes: int, policy: NotificationPolicy) -> bool:
    """هل اللحظة داخل نافذة الهدوء [from, until) مع لفّ منتصف الليل."""
    if policy.quiet_from is None:
        return False
    moment = minutes % MINUTES_PER_DAY
    start, end = policy.quiet_from, policy.quiet_until
    if start == end:
        return False
    if start < end:
        return start <= moment < end
    return moment >= start or moment < end


def policy_decide(
    notifications: Iterable,
    policy: NotificationPolicy,
    now_minutes: int,
    recent_keys: Mapping | None = None,
) -> dict:
    """يقرر لكل إشعار: show / quiet_hold / suppressed / below_floor / bad.

    recent_keys: آخر ظهور لكل dedupe_key (بالدقائق)؛ يعيد نسخة محدثة
    بظهور الجديد فقط — القرار صافٍ والعرض الفعلي لاحق.
    """
    seen = dict(recent_keys or {})
    rows: list = []
    for notification in notifications:
        if not isinstance(notification, Mapping):
            rows.append({"decision": "bad", "reason": "ليس Mapping"})
            continue
        event_id = str(notification.get("event_id", "")).strip()
        urgency = str(notification.get("urgency", "")).strip().lower()
        kind = str(notification.get("kind", "")).strip()
        if not event_id or urgency not in URGENCIES or not kind:
            rows.append({"event_id": event_id, "decision": "bad", "reason": "حقول ناقصة"})
            continue
        if _urgency_rank(urgency) < _urgency_rank(policy.min_urgency):
            rows.append({"event_id": event_id, "decision": "below_floor"})
            continue
        dedupe_key = str(notification.get("dedupe_key", "")).strip() or f"{kind}:{urgency}"
        last_seen = seen.get(dedupe_key)
        if last_seen is not None and (now_minutes - last_seen) < policy.dedupe_window_minutes:
            rows.append({"event_id": event_id, "decision": "suppressed",
                         "reason": f"مكرر خلال {policy.dedupe_window_minutes} دقيقة"})
            continue
        if _in_quiet(now_minutes, policy) and _urgency_rank(urgency) < _urgency_rank(policy.quiet_urgency_floor):
            rows.append({"event_id": event_id, "decision": "quiet_hold",
                         "reason": "داخل ساعات الهدوء"})
            continue
        seen[dedupe_key] = float(now_minutes)
        rows.append({"event_id": event_id, "decision": "show",
                     "channels": list(policy.channels)})
    return {"rows": rows, "recent_keys": seen}
