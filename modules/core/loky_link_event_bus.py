# -*- coding: utf-8 -*-
"""ناقل أحداث محلي للخادم (نشر/اشتراك بحصص).

اشتراكات بقنوات معروفة، نشر يوزع على المشتركين، سجل أحداث
محصور للاسترجاع المتأخر، وسقف أحداث لكل اشتراك (بلا تراكم
لا نهائي). بلا خيوط — استدعاء مباشر.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field

CHANNELS = frozenset({"sync", "attachments", "presence", "errors"})
_MAX_LOG = 500
_MAX_BUFFER_PER_SUB = 100


@dataclass(frozen=True)
class Event:
    """حدث: قناة، نوع، حمولة نصية صغيرة، تسلسل."""

    channel: str
    kind: str
    payload: str
    seq: int


@dataclass
class _Subscription:
    channels: frozenset[str]
    buffer: list[Event] = field(default_factory=list)
    max_buffer: int = _MAX_BUFFER_PER_SUB


class LocalEventBus:
    """ناقل محلي: اشتراك، نشر، سجل محصور."""

    def __init__(self, max_log: int = _MAX_LOG) -> None:
        if max_log <= 0:
            raise ValueError("سقف سجل غير صالح")
        self._max_log = max_log
        self._log: list[Event] = []
        self._subs: dict[int, _Subscription] = {}
        self._seq = itertools.count(1)

    def subscribe(self, channels: list[str], max_buffer: int = _MAX_BUFFER_PER_SUB) -> int:
        """اشتراك بقنوات: يعيد معرف اشتراك."""
        clean = [c for c in channels if c in CHANNELS]
        if not clean:
            raise ValueError("لا قنوات صالحة في: %r" % channels)
        if max_buffer <= 0 or max_buffer > _MAX_BUFFER_PER_SUB:
            raise ValueError("حد مخزن خارج النطاق")
        sid = id(object())
        # معرف عدّادي بسيط
        sid = next(self._seq)
        self._subs[sid] = _Subscription(frozenset(clean), max_buffer=max_buffer)
        return sid

    def unsubscribe(self, sub_id: int) -> bool:
        return self._subs.pop(sub_id, None) is not None

    def publish(self, channel: str, kind: str, payload: str = "") -> Event | None:
        """نشر حدث: يوزع على المشتركين ويُسجل. None عند رفض."""
        if channel not in CHANNELS:
            return None
        if len(payload) > 1024:
            return None
        if not kind:
            return None
        ev = Event(channel, kind, payload, next(self._seq))
        self._log.append(ev)
        while len(self._log) > self._max_log:
            self._log.pop(0)
        for sub in self._subs.values():
            if channel in sub.channels:
                sub.buffer.append(ev)
                while len(sub.buffer) > sub.max_buffer:
                    sub.buffer.pop(0)
        return ev

    def poll(self, sub_id: int) -> list[Event]:
        """سحب أحداث الاشتراك (يفرغ المخزن)."""
        sub = self._subs.get(sub_id)
        if sub is None:
            return []
        out = sub.buffer[:]
        sub.buffer.clear()
        return out

    def recent(self, channel: str | None = None, limit: int = 20) -> list[Event]:
        """آخر الأحداث من السجل (بلا سحب)."""
        if limit <= 0:
            return []
        src = self._log if channel is None else [e for e in self._log if e.channel == channel]
        return src[-limit:]

    def sub_count(self) -> int:
        return len(self._subs)

    def log_size(self) -> int:
        return len(self._log)
