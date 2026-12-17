# -*- coding: utf-8 -*-
"""إزالة تكرار أحداث الخادم المحلي بنافذة زمنية.

حدث بنفس البصمة خلال نافذة يُهمَل (قادم من إعادة محاولة
الرفيق مثلًا). بصمة تجزئة قصيرة، سجل محصور، وإحصاء مهملات.
"""

from __future__ import annotations

from dataclasses import dataclass

_MAX_ENTRIES = 500


@dataclass(frozen=True)
class DedupVerdict:
    """قرار: جديد أم مكرر، مع بصمة العينة."""

    fresh: bool
    fingerprint: str
    duplicates_seen: int = 0


class EventDeduper:
    """مزيل تكرار: بصمة (قناة+نوع+حمولة) بنافذة زمنية."""

    def __init__(self, window_seconds: float = 60.0, max_entries: int = _MAX_ENTRIES) -> None:
        if window_seconds <= 0 or max_entries <= 0:
            raise ValueError("قيم مزيل تكرار غير صالحة")
        self._window = window_seconds
        self._max = max_entries
        self._seen: dict[str, float] = {}
        self._dropped = 0

    @staticmethod
    def fingerprint(channel: str, kind: str, payload: str) -> str:
        h = 2166136261
        for c in (channel + "|" + kind + "|" + payload):
            h = ((h ^ ord(c)) * 16777619) & 0xFFFFFFFF
        return "%08x" % h

    def check(self, channel: str, kind: str, payload: str, now: float) -> DedupVerdict:
        """فحص حدث: جديد يسجل، مكرر يعدّ ويهمل."""
        fp = self.fingerprint(channel, kind, payload)
        last = self._seen.get(fp)
        if last is not None and (now - last) < self._window:
            self._dropped += 1
            return DedupVerdict(False, fp, self._dropped)
        self._seen[fp] = now
        if len(self._seen) > self._max:
            oldest = min(self._seen, key=self._seen.get)  # type: ignore[arg-type]
            del self._seen[oldest]
        return DedupVerdict(True, fp)

    def dropped_count(self) -> int:
        return self._dropped

    def tracked(self) -> int:
        return len(self._seen)

    def reset(self) -> None:
        self._seen.clear()
        self._dropped = 0
