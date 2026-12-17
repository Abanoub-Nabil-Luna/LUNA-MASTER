"""luna_event_bus — ناقل أحداث بسيط داخل الذاكرة.

اشتراكات بأسماء وأنماط wildcard. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class EventBus:
    "نشر/اشتراك مع دعم نمط 'app.*'."

    def __init__(self):
        self._subscribers = []
        self._history = []

    def subscribe(self, pattern, handler):
        "يشترك بمعالج لنمط."
        if not callable(handler):
            raise ValueError("handler must be callable")
        pattern = str(pattern or "").strip()
        if not pattern:
            raise ValueError("empty pattern")
        entry = {"pattern": pattern, "handler": handler, "active": True}
        self._subscribers.append(entry)
        return len(self._subscribers) - 1

    def unsubscribe(self, index):
        "يلغي اشتراكًا بفهرسه."
        if not 0 <= int(index) < len(self._subscribers):
            raise ValueError("bad subscription index")
        self._subscribers[int(index)]["active"] = False

    def _matches(self, pattern, event_name):
        "مطابقة نمط بسيط بنجمة وحيدة."
        if pattern == "*":
            return True
        if pattern.endswith(".*"):
            return event_name.startswith(pattern[:-1])
        if pattern.startswith("*."):
            suffix = pattern[1:]
            return event_name.endswith(suffix)
        return pattern == event_name

    def publish(self, event_name, payload=None):
        "ينشر حدثًا لكل المشتركين المطابقين."
        event_name = str(event_name or "").strip()
        if not event_name:
            raise ValueError("empty event name")
        delivered = []
        for entry in self._subscribers:
            if not entry["active"]:
                continue
            if self._matches(entry["pattern"], event_name):
                entry["handler"](event_name, payload)
                delivered.append(entry["pattern"])
        self._history.append({"event": event_name, "payload": payload,
                              "delivered": len(delivered)})
        return delivered

    def history(self, event_name=None):
        "أحداث منشورة سابقًا."
        if event_name is None:
            return list(self._history)
        return [h for h in self._history if h["event"] == event_name]

    def clear_history(self):
        "يمسح السجل."
        self._history.clear()

    def active_count(self):
        "عدد الاشتراكات النشطة."
        return sum(1 for e in self._subscribers if e["active"])


def collect_events():
    "يرجع (ناقل، قائمة تجمع الأحداث)."
    bus = EventBus()
    collected = []

    def handler(name, payload):
        collected.append((name, payload))

    bus.subscribe("*", handler)
    return bus, collected


__all__ = ["EventBus", "collect_events"]
