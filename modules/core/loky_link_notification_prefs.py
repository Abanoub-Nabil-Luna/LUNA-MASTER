# -*- coding: utf-8 -*-
"""تفضيلات إشعارات محلية — النظام #21 (محلي فقط).

تفضيلات لكل نوع إشعار: تشغيل، صوت، اهتزاز، مع قيم
افتراضية آمنة ومنع أنواع مجهولة. في الذاكرة فقط.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

NOTIFICATION_KINDS = ("new_message", "attachment_done", "sync_failed", "pairing")
DEFAULTS = {
    "enabled": True,
    "sound": False,
    "vibrate": True,
}


class NotificationPrefsError(ValueError):
    """خطأ تحقق في تفضيلات الإشعارات."""


class NotificationPrefs:
    """تفضيلات لكل نوع بقاموس قيم محصورة."""

    def __init__(self) -> None:
        self._prefs: Dict[str, Dict[str, Any]] = {
            k: dict(DEFAULTS) for k in NOTIFICATION_KINDS
        }

    def _check_kind(self, kind: str) -> None:
        if kind not in NOTIFICATION_KINDS:
            raise NotificationPrefsError("نوع إشعار غير معروف: " + str(kind))

    def get(self, kind: str) -> Dict[str, Any]:
        """نسخة من تفضيلات نوع."""
        self._check_kind(kind)
        return dict(self._prefs[kind])

    def set(self, kind: str, key: str, value: Any) -> bool:
        """تعديل مفتاح معروف بقيمة مناسبة فقط."""
        self._check_kind(kind)
        if key not in DEFAULTS:
            return False
        if not isinstance(value, bool):
            return False
        self._prefs[kind][key] = value
        return True

    def set_all(self, key: str, value: bool) -> int:
        """تعديل مفتاح لكل الأنواع؛ يعيد عدد الأنواع المعدلة."""
        if key not in DEFAULTS or not isinstance(value, bool):
            return 0
        for kind in NOTIFICATION_KINDS:
            self._prefs[kind][key] = value
        return len(NOTIFICATION_KINDS)

    def muted_kinds(self) -> Optional[list]:
        """أنواع مطفأة تمامًا، أو None إن لا شيء."""
        out = [k for k in NOTIFICATION_KINDS if not self._prefs[k]["enabled"]]
        return out or None

    def reset(self, kind: str) -> None:
        """إعادة نوع للافتراضي."""
        self._check_kind(kind)
        self._prefs[kind] = dict(DEFAULTS)

    def reset_all(self) -> None:
        for k in NOTIFICATION_KINDS:
            self._prefs[k] = dict(DEFAULTS)
