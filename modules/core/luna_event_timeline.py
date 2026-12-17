"""Event timeline index for research evidence (companion to loky_deep_research).

System #7 (internet_research) audit gap: the deep-research engine stores and
checks PUBLISH dates only; the date an event actually OCCURRED has no first-class
representation. This module adds that missing layer as a pure, bounded data
store: validated event records with explicit date parsing (no guessing — a
year-only value is "unavailable", matching the engine's stated philosophy),
publish/event anomaly flags, range queries, staleness by event date, monthly
grouping, and a deterministic Arabic text renderer.

It performs no network I/O and neither imports nor modifies loky_deep_research.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from datetime import date, timedelta
from typing import Any, Mapping

__all__ = [
    "DEFAULT_MAX_EVENTS",
    "EventRecord",
    "EventTimeline",
    "MAX_NOTE_LENGTH",
    "MAX_SOURCE_LENGTH",
    "MAX_TITLE_LENGTH",
    "PUBLISH_TOLERANCE_DAYS",
    "TimelineError",
    "parse_date_loose",
    "render_timeline",
]

DEFAULT_MAX_EVENTS = 1_000
MAX_TITLE_LENGTH = 120
MAX_SOURCE_LENGTH = 300
MAX_NOTE_LENGTH = 200
# سماحية نشر-قبل-وقوع لأخطاء المناطق الزمنية ومصادر التاريخ (يومان).
PUBLISH_TOLERANCE_DAYS = 2
_MAX_EVENTS_LIMIT = 100_000

_EVENT_ID_RE = re.compile(r"^evt-[0-9]{6,}$")
_TITLE_RE = re.compile(r"^\S(.*\S)?$")

# صيغ مقبولة صراحةً فقط: ISO وتواريخ مفصولة بشرطة أو مائلة — لا تخمين.
_ISO_DATE_RE = re.compile(r"^([0-9]{4})-([0-9]{1,2})-([0-9]{1,2})$")
_SLASH_DATE_RE = re.compile(r"^([0-9]{4})/([0-9]{1,2})/([0-9]{1,2})$")
_YEAR_MONTH_RE = re.compile(r"^([0-9]{4})-([0-9]{1,2})$")
# بادئة تاريخ ISO داخل نص datetime كامل (2025-01-05T10:00:00Z).
_DATETIME_PREFIX_RE = re.compile(r"^([0-9]{4})-([0-9]{2})-([0-9]{2})[T ]")

_ARABIC_INDIC = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


class TimelineError(ValueError):
    """خطأ في فهرس الخط الزمني مع رمز سبب قابل للفحص."""

    def __init__(self, reason: str, detail: str = "") -> None:
        super().__init__(f"{reason}" + (f": {detail}" if detail else ""))
        self.reason = reason


def parse_date_loose(value: Any) -> "date | None":
    """تحليل تاريخ من الصيغ المعلنة فقط — يعيد None إن لم تتوفر صيغة كاملة.

    الفلسفة نفسها لوحدة البحث العميق: سنة بلا شهر/يوم لا تُقدَّر كتاريخ
    كامل وتُعامل كغير متاح؛ لا تخمين ولا افتراض أول/آخر الشهر.
    """
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        return None
    text = value.strip().translate(_ARABIC_INDIC)
    if not text:
        return None
    match = _DATETIME_PREFIX_RE.match(text)
    if match:
        try:
            return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
        except ValueError:
            return None
    match = _ISO_DATE_RE.match(text) or _SLASH_DATE_RE.match(text)
    if match:
        try:
            return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
        except ValueError:
            return None
    # سنة-شهر فقط: غير مؤهل كتاريخ وقوع كامل.
    return None


def _coerce_date(value: Any, *, required: bool, reason_required: str) -> "tuple[date | None, str | None]":
    """تحويل آمن لتاريخ اختياري/إلزامي مع سبب الحالة الخاصة."""
    if value is None:
        if required:
            raise TimelineError(reason_required)
        return None, None
    parsed = parse_date_loose(value)
    if parsed is None:
        if required:
            raise TimelineError(reason_required, str(value)[:40])
        # تاريخ نشر غير قابل للتحليل: يُحفظ كغير متاح مع وسم صريح.
        return None, "publish_unparseable"
    return parsed, None


@dataclass(frozen=True)
class EventRecord:
    """سجل حدث مجمّد: تاريخ وقوع أولًا وتاريخ نشر ثانوي مع وسوم شذوذ."""

    event_id: str
    title: str
    event_date: date
    publish_date: "date | None"
    source: str = ""
    note: str = ""
    created_at_ms: int = 0
    anomalies: "tuple[str, ...]" = ()

    def __post_init__(self) -> None:
        if not isinstance(self.event_id, str) or not _EVENT_ID_RE.match(self.event_id):
            raise TimelineError("event_id_invalid", str(self.event_id)[:40])
        if not isinstance(self.title, str) or not _TITLE_RE.match(self.title) or len(self.title) > MAX_TITLE_LENGTH:
            raise TimelineError("title_invalid")
        if not isinstance(self.event_date, date):
            raise TimelineError("event_date_required")
        if self.publish_date is not None and not isinstance(self.publish_date, date):
            raise TimelineError("publish_date_invalid")
        if not isinstance(self.source, str) or len(self.source) > MAX_SOURCE_LENGTH:
            raise TimelineError("source_invalid")
        if not isinstance(self.note, str) or len(self.note) > MAX_NOTE_LENGTH:
            raise TimelineError("note_invalid")
        if isinstance(self.created_at_ms, bool) or not isinstance(self.created_at_ms, int) or self.created_at_ms < 0:
            raise TimelineError("timestamp_invalid")
        if not isinstance(self.anomalies, tuple) or not all(isinstance(a, str) for a in self.anomalies):
            raise TimelineError("anomalies_invalid")


class EventTimeline:
    """فهرس أحداث محدود الذاكرة مفتاحه (العنوان، تاريخ الوقوع).

    السعة فشل-مغلق: عند الامتلاء يُرفض الإضافة بلا طرد — الخط الزمني
    التاريخي لا يُفقد أحداثه قسرًا. ليست خيط-الآمان عمدًا.
    """

    def __init__(self, *, max_events: int = DEFAULT_MAX_EVENTS, clock_ms=None) -> None:
        if isinstance(max_events, bool) or not isinstance(max_events, int) or not 1 <= max_events <= _MAX_EVENTS_LIMIT:
            raise TimelineError("max_events_invalid")
        self._max_events = max_events
        self._clock_ms = clock_ms or (lambda: 0)
        self._events: "dict[tuple[str, str], EventRecord]" = {}
        self._counter = 0

    # -- إضافة -----------------------------------------------------------

    def add(
        self,
        title: str,
        event_date_raw: Any,
        *,
        publish_date_raw: Any = None,
        source: str = "",
        note: str = "",
        at_ms: int | None = None,
    ) -> EventRecord:
        """يضيف حدثًا: تاريخ الوقوع إلزامي قابل للتحليل، والنشر اختياري موسوم."""
        if at_ms is None:
            at_ms = self._clock_ms()
        if isinstance(at_ms, bool) or not isinstance(at_ms, int) or at_ms < 0:
            raise TimelineError("timestamp_invalid", "at_ms")
        event_date, _ = _coerce_date(event_date_raw, required=True, reason_required="event_date_required")
        publish_date, publish_flag = _coerce_date(publish_date_raw, required=False, reason_required="")

        anomalies: "list[str]" = []
        if publish_flag:
            anomalies.append(publish_flag)
        if publish_date is not None and event_date is not None:
            if publish_date < event_date - timedelta(days=PUBLISH_TOLERANCE_DAYS):
                # النشر قبل الوقوع بما يتجاوز السماحية = شذوذ بيانات موسوم لا رفض.
                anomalies.append("publish_precedes_event")
            if publish_date > event_date + timedelta(days=365):
                anomalies.append("publish_delay_over_year")

        key = (title, event_date.isoformat())
        existing = self._events.get(key)
        if existing is not None:
            raise TimelineError("duplicate_event", existing.event_id)
        if len(self._events) >= self._max_events:
            raise TimelineError("capacity_full")

        self._counter += 1
        record = EventRecord(
            event_id="evt-{:06d}".format(self._counter),
            title=title,
            event_date=event_date,
            publish_date=publish_date,
            source=source,
            note=note,
            created_at_ms=at_ms,
            anomalies=tuple(anomalies),
        )
        self._events[key] = record
        return record

    # -- قراءة -----------------------------------------------------------

    def get_by_id(self, event_id: str) -> EventRecord:
        for record in self._events.values():
            if record.event_id == event_id:
                return record
        raise TimelineError("event_unknown", str(event_id)[:40])

    def range_query(self, start: Any, end: Any) -> "tuple[EventRecord, ...]":
        """أحداث ضمن مدى شامل مرتبة زمنيًا ثم بمعرّفها استقرارًا."""
        start_date, _ = _coerce_date(start, required=True, reason_required="range_date_invalid")
        end_date, _ = _coerce_date(end, required=True, reason_required="range_date_invalid")
        if start_date > end_date:
            raise TimelineError("range_order_invalid")
        selected = [r for r in self._events.values() if start_date <= r.event_date <= end_date]
        selected.sort(key=lambda r: (r.event_date, r.event_id))
        return tuple(selected)

    def staleness(self, *, now: Any, max_age_days: int) -> "tuple[EventRecord, ...]":
        """أحداث تجاوز عمر وقوعها الحد — القياس بتاريخ الوقوع لا النشر."""
        now_date, _ = _coerce_date(now, required=True, reason_required="now_date_invalid")
        if isinstance(max_age_days, bool) or not isinstance(max_age_days, int) or max_age_days <= 0:
            raise TimelineError("max_age_invalid")
        cutoff = now_date - timedelta(days=max_age_days)
        stale = [r for r in self._events.values() if r.event_date < cutoff]
        stale.sort(key=lambda r: (r.event_date, r.event_id))
        return tuple(stale)

    def anomalies(self) -> "tuple[EventRecord, ...]":
        """كل السجلات الموسومة بشذوذ — مراجعة بشرية وليست رفضًا صامتًا."""
        flagged = [r for r in self._events.values() if r.anomalies]
        flagged.sort(key=lambda r: (r.event_date, r.event_id))
        return tuple(flagged)

    def group_by_month(self) -> "dict[str, int]":
        """توزيع شهري حتمي: YYYY-MM -> العدد، مرتبًا تصاعديًا."""
        counts: "dict[str, int]" = {}
        for record in self._events.values():
            key = record.event_date.strftime("%Y-%m")
            counts[key] = counts.get(key, 0) + 1
        return dict(sorted(counts.items()))

    def summary(self) -> "dict[str, Any]":
        return {
            "total": len(self._events),
            "anomalous": len(self.anomalies()),
            "earliest": min((r.event_date for r in self._events.values()), default=None),
            "latest": max((r.event_date for r in self._events.values()), default=None),
            "by_month": self.group_by_month(),
        }

    @property
    def size(self) -> int:
        return len(self._events)


# -- العرض النصي الحتمي ---------------------------------------------------

_ANOMALY_MARKS_AR: "dict[str, str]" = {
    "publish_precedes_event": "!نشر-قبل-الوقوع",
    "publish_unparseable": "!نشر-غير-مقروء",
    "publish_delay_over_year": "!تأخير-نشر-سنة",
}


def render_timeline(records: Any, *, now: Any = None) -> str:
    """عرض نصي عربي حتمي للخط الزمني — نقية بلا أي I/O.

    حدث بتاريخ وقوع مستقبلي (مقارنة بـ now إن قُدم) يوسم صراحةً بدل إخفائه.
    """
    if not isinstance(records, (list, tuple)):
        raise TimelineError("records_not_list")
    now_date = None
    if now is not None:
        now_date, _ = _coerce_date(now, required=True, reason_required="now_date_invalid")
    normalized: "list[EventRecord]" = []
    for item in records:
        if not isinstance(item, EventRecord):
            raise TimelineError("record_not_event")
        normalized.append(item)
    normalized.sort(key=lambda r: (r.event_date, r.event_id))

    lines: "list[str]" = ["الخط الزمني — الأحداث: {}".format(len(normalized))]
    for record in normalized:
        marks = [_ANOMALY_MARKS_AR.get(a, "!" + a) for a in record.anomalies]
        if now_date is not None and record.event_date > now_date:
            marks.append("!حدث-مستقبلي")
        publish_text = record.publish_date.isoformat() if record.publish_date else "غير-متاح"
        suffix = (" [" + "، ".join(marks) + "]") if marks else ""
        lines.append(
            "{} {} {} [نشر: {}]{}".format(
                record.event_id, record.event_date.isoformat(), record.title[:40], publish_text, suffix
            )
        )
    return "\n".join(lines)

