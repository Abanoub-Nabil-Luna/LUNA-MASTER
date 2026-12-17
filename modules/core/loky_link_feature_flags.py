# -*- coding: utf-8 -*-
"""أعلام ميزات محلية للنظام #21 (اتصال رفيق VEIO — بلا شبكة).

أعلام مع قيم منطقية، قاعدة افتراضية آمنة (مطفأة)، تمكين
بقائمة بيضاء، وتصدير لقاموس بسيط. كل شيء في الذاكرة.
"""

from __future__ import annotations

from typing import Dict, Iterable, Set

KNOWN_FLAGS = {
    "attachments_upload": False,
    "voice_notes": False,
    "background_sync": False,
    "push_notify": False,
    "quiet_hours": True,
}


class FeatureFlags:
    """حاوية أعلام مع منع أعلام مجهولة."""

    def __init__(self, defaults: Dict[str, bool] = None):
        self._flags: Dict[str, bool] = dict(KNOWN_FLAGS)
        if defaults:
            for k, v in defaults.items():
                if k in KNOWN_FLAGS:
                    self._flags[k] = bool(v)

    def get(self, name: str) -> bool:
        """قيمة علم معروف، وإلا False دائمًا (آمن افتراضيًا)."""
        return self._flags.get(name, False)

    def set(self, name: str, value: bool) -> bool:
        """تعديل علم معروف فقط؛ يعيد True إن نجح."""
        if name not in KNOWN_FLAGS:
            return False
        self._flags[name] = bool(value)
        return True

    def enable_many(self, names: Iterable[str]) -> Set[str]:
        """تمكين مجموعة؛ يعيد المقبول منها فعليًا."""
        accepted = set()
        for n in names:
            if self.set(n, True):
                accepted.add(n)
        return accepted

    def snapshot(self) -> Dict[str, bool]:
        """نسخة كاملة للعرض أو التصدير."""
        return dict(self._flags)

    def enabled_count(self) -> int:
        return sum(1 for v in self._flags.values() if v)

    def reset(self) -> None:
        self._flags = dict(KNOWN_FLAGS)
