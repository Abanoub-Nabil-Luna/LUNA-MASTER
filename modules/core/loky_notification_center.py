# -*- coding: utf-8 -*-
"""LOKY-063 — مركز الإشعارات الذكي.

قلب سياسة إشعارات خالص: طابور أولويات مع تجميع المكررات (coalescing)،
ساعات هدوء تؤجل غير العاجل، حد أقصى للدفعة، ومُرسِل مُحقن (المتصل
يحدد كيف يُظهر الإشعار فعلًا على ويندوز). لا يستدعي نظامًا بنفسه.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

LOW, NORMAL, HIGH, CRITICAL = 0, 1, 2, 3
PRIORITIES = {LOW, NORMAL, HIGH, CRITICAL}


@dataclass
class Notification:
    """إشعار واحد بأولوية وملف تعريفي للتجميع."""
    notif_id: str
    title: str
    body: str = ""
    priority: int = NORMAL
    dedupe_key: Optional[str] = None     # نفس المفتاح = تُجمَّع بدل التكرار
    deliverable_in_quiet: bool = False   # هل يعبر ساعات الهدوء؟


@dataclass
class DeliveryResult:
    """حصيلة دفعة تسليم."""
    delivered: List[str] = field(default_factory=list)
    deferred: List[str] = field(default_factory=list)
    coalesced: int = 0


class NotificationCenter:
    """مركز الإشعارات: طابور + سياسة تسليم صريحة + مُرسِل محقون."""

    def __init__(self, dispatcher: Callable[[Notification], None],
                 quiet_hours: Optional[tuple] = None,
                 max_batch: int = 5) -> None:
        if max_batch < 1:
            raise ValueError("max_batch يجب أن يكون 1 على الأقل")
        self._dispatch = dispatcher
        self.quiet_hours = quiet_hours   # (بداية, نهاية) على مدار 0..24
        self.max_batch = max_batch
        self._queue: Dict[str, Notification] = {}

    def push(self, notif: Notification) -> Dict[str, object]:
        """إضافة إشعار: مكرر بنفس مفتاح التجميع يُستبدل ويُعدّ."""
        if notif.priority not in PRIORITIES:
            raise ValueError(f"أولوية غير معروفة: {notif.priority}")
        if notif.dedupe_key and notif.dedupe_key in self._queue:
            old = self._queue[notif.dedupe_key]
            notif.body = (old.body + " | " + notif.body).strip(" |")
            self._queue[notif.dedupe_key] = notif
            return {"action": "coalesced", "queue_size": len(self._queue)}
        self._queue[notif.notif_id] = notif
        return {"action": "queued", "queue_size": len(self._queue)}

    def _in_quiet(self, hour: float) -> bool:
        if not self.quiet_hours:
            return False
        start, end = self.quiet_hours
        if start <= end:
            return start <= hour < end
        return hour >= start or hour < end   # فترة تعبر منتصف الليل

    def flush(self, current_hour: float) -> DeliveryResult:
        """تسليم دفعة وفق السياسة: العاجل يعبر الهدوء، والباقي يُؤجل."""
        result = DeliveryResult()
        ids = sorted(
            self._queue,
            key=lambda i: (-self._queue[i].priority, i),
        )
        for nid in ids:
            if len(result.delivered) >= self.max_batch:
                break  # الباقي يبقى في الطابور للدفعة التالية
            n = self._queue[nid]
            if self._in_quiet(current_hour) and not n.deliverable_in_quiet and n.priority < CRITICAL:
                result.deferred.append(nid)
                continue
            self._dispatch(n)
            result.delivered.append(nid)
            del self._queue[nid]
        return result

    def pending(self) -> List[str]:
        return sorted(self._queue)

    def pending_count(self) -> int:
        return len(self._queue)
