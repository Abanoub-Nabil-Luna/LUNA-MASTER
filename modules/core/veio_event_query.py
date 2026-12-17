# -*- coding: utf-8 -*-
"""طبقة استعلام موحدة فوق سجل أحداث الجلسات (VEIO) — منطق خالص بلا I/O.

هذه الطبقة تخدم الأنظمة 2/5/7/10/24: كل ما يريد قراءة أحداث الجلسات
(محرك التفكير، أدوات المستندات، البحث العميق، بطاقة التصحيحات، لوحة الأخطاء)
يمر من هنا حتى تكون دلالات الفلترة والترتيب والتصفح واحدة في كل مكان.

العقد:
- المدخل: قائمة أحداث خام (Mapping) كما تخزنها veio_session_event_store.
- المخرج: قوائم جديدة فقط — لا تُعدَّل الأحداث الأصلية أبدًا، ولا يُكتب أي ملف.
- الحقول المعروفة: type, session_id, ts, text, payload. أي حدث مخالف للشكل
  لا يُرمى ولا يُفشل الاستعلام: يُتخطى ويُحصى في skipped_malformed.

دلالات موحدة:
- ts يقبل ISO-8601 نصًا أو datetime؛ التواريخ بلا منطقة زمنية تعامل UTC.
- الفاصل [since, until] شامل من الجهتين؛ order=desc يعكس الترتيب الزمني فقط.
- limit/offset تصفح ثابت النتيجة: الترتيب محسوم قبل التصفح دائمًا.
- redactor دالة اختيارية تُطبق على نص كل حدث قبل الإرجاع (حماية أسرار).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Iterable, Mapping, Sequence

__all__ = [
    "EventQuery",
    "QueryStats",
    "parse_ts",
    "validate_query",
    "apply_query",
    "project",
    "group_count",
    "bucket_by_interval",
    "page_of",
]

EVENT_TYPE_RE = re.compile(r"^[a-z][a-z0-9_.]{0,63}$")
KNOWN_FIELDS = ("type", "session_id", "ts", "text", "payload")


def parse_ts(value: Any) -> datetime | None:
    """يحوّل قيمة زمنية إلى datetime واعية بالمنطقة، أو None إن تعذر.

    يقبل datetime كما هو (ويضيف UTC إن كان ساذجًا)، ونص ISO-8601،
    وطابعًا رقميًا بالثواني. لا يرفع استثناء أبدًا — القراءة يجب أن لا تنكسر
    بسبب حدث واحد فاسد.
    """
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            return datetime.fromtimestamp(float(value), tz=timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        try:
            parsed = datetime.fromisoformat(text)
        except ValueError:
            return None
        return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed
    return None


@dataclass(frozen=True)
class EventQuery:
    """استعلام أحداث صريح وغير قابل للتعديل بعد الإنشاء."""

    event_types: tuple[str, ...] = ()
    session_ids: tuple[str, ...] = ()
    since: str | None = None
    until: str | None = None
    text_contains: str | None = None
    order: str = "asc"
    limit: int | None = None
    offset: int = 0

    def normalized(self) -> "EventQuery":
        """نسخة مطبعة: أنواع مؤهلها بلا تكرار، والنصوص مقصوصة الحواف."""
        return EventQuery(
            event_types=tuple(dict.fromkeys(t.strip() for t in self.event_types if t.strip())),
            session_ids=tuple(dict.fromkeys(s.strip() for s in self.session_ids if s.strip())),
            since=self.since.strip() if isinstance(self.since, str) else self.since,
            until=self.until.strip() if isinstance(self.until, str) else self.until,
            text_contains=self.text_contains.strip() if isinstance(self.text_contains, str) else self.text_contains,
            order="desc" if self.order == "desc" else "asc",
            limit=self.limit,
            offset=max(0, int(self.offset)),
        )


@dataclass(frozen=True)
class QueryStats:
    """إحصاء تنفيذ الاستعلام — للشفافية في اللوحات والاختبارات."""

    returned: int
    skipped_malformed: int
    filtered_out: int
    order: str


def validate_query(query: EventQuery) -> list[str]:
    """يعيد قائمة مشاكل صياغة الاستعلام — فارغة تعني صالحًا.

    لا يرفع استثناءات: المُنادي يقرر أيعرض الأخطاء للمستخدم أم يسجلها،
    والتحقق يجب أن يصلح للاستخدام في الواجهة كما في الخلفية.
    """
    problems: list[str] = []
    for event_type in query.event_types:
        if not EVENT_TYPE_RE.match(event_type):
            problems.append(f"نوع حدث غير صالح: {event_type!r}")
    if query.order not in ("asc", "desc"):
        problems.append(f"ترتيب غير معروف: {query.order!r}")
    if query.limit is not None and (not isinstance(query.limit, int) or query.limit < 0):
        problems.append(f"limit يجب أن يكون int غير سالب: {query.limit!r}")
    if query.offset < 0:
        problems.append(f"offset لا يقبل سالبًا: {query.offset!r}")
    since_ts = parse_ts(query.since) if query.since else None
    until_ts = parse_ts(query.until) if query.until else None
    if query.since and since_ts is None:
        problems.append(f"since ليس زمنًا مفهومًا: {query.since!r}")
    if query.until and until_ts is None:
        problems.append(f"until ليس زمنًا مفهومًا: {query.until!r}")
    if since_ts and until_ts and since_ts > until_ts:
        problems.append("since بعد until — الفاصل الزمني مقلوب")
    return problems


def _event_sort_key(event: Mapping[str, Any]) -> tuple:
    """مفتاح ترتيب ثابت: الزمن ثم session_id ثم type ثم تسلسل النص."""
    ts = parse_ts(event.get("ts"))
    epoch = ts.timestamp() if ts else float("inf")
    return (epoch, str(event.get("session_id", "")), str(event.get("type", "")), str(event.get("text", "")))


def apply_query(
    events: Sequence[Mapping[str, Any]],
    query: EventQuery,
    redactor: Callable[[str], str] | None = None,
) -> tuple[list[dict], QueryStats]:
    """يطبق الاستعلام على أحداث خام ويعيد (نسخ مطبعة، إحصاء).

    الحقول غير المعروفة تُحفظ كما هي في النسخة — الطبقة قارئ لا منقّح.
    redactor إن وُجد تُطبق على حقل text فقط، ولا تلمس payload إطلاقًا
    لأن بنية payload يملكها المُخزن لا هذا الاستعلام.
    """
    normalized = query.normalized()
    for problem in validate_query(normalized):
        raise ValueError(f"استعلام غير صالح: {problem}")

    since_ts = parse_ts(normalized.since) if normalized.since else None
    until_ts = parse_ts(normalized.until) if normalized.until else None
    needle = normalized.text_contains.lower() if normalized.text_contains else None

    out: list[dict] = []
    skipped = 0
    filtered = 0
    for raw in events:
        if not isinstance(raw, Mapping):
            skipped += 1
            continue
        event_type = raw.get("type")
        if not isinstance(event_type, str):
            skipped += 1
            continue
        if normalized.event_types and event_type not in normalized.event_types:
            filtered += 1
            continue
        session_id = raw.get("session_id")
        if normalized.session_ids and session_id not in normalized.session_ids:
            filtered += 1
            continue
        ts = parse_ts(raw.get("ts"))
        if since_ts and (ts is None or ts < since_ts):
            filtered += 1
            continue
        if until_ts and (ts is None or ts > until_ts):
            filtered += 1
            continue
        text = raw.get("text")
        if needle is not None:
            if not isinstance(text, str) or needle not in text.lower():
                filtered += 1
                continue
        copy: dict = dict(raw)
        if redactor is not None and isinstance(copy.get("text"), str):
            copy["text"] = redactor(copy["text"])
        out.append(copy)

    out.sort(key=_event_sort_key, reverse=(normalized.order == "desc"))
    total_ordered = len(out)
    window = out[normalized.offset:]
    if normalized.limit is not None:
        window = window[: normalized.limit]
    stats = QueryStats(
        returned=len(window),
        skipped_malformed=skipped,
        filtered_out=filtered,
        order=normalized.order,
    )
    return window, stats


def project(
    events: Iterable[Mapping[str, Any]],
    fields: Sequence[str],
) -> list[dict]:
    """إسقاط حقول فقط — يُستخدم قبل عرض الأحداث في أي واجهة.

    الحقل المطلوب غير الموجود يظهر بقيمة None صراحة حتى تعرف الواجهة
    أن الحقل مطلوب وفارغ، لا أنه نُسي خارج الإسقاط.
    """
    if not fields:
        raise ValueError("project يتطلب حقلًا واحدًا على الأقل")
    wanted = tuple(fields)
    projected: list[dict] = []
    for event in events:
        projected.append({name: event.get(name) for name in wanted})
    return projected


def group_count(
    events: Iterable[Mapping[str, Any]],
    key: str,
) -> dict[str, int]:
    """عدّ الأحداث مجمعة على حقل — الأحداث بلا الحقل تُحصى تحت 'بدون_قيمة'."""
    if key not in KNOWN_FIELDS and not key.startswith("payload."):
        raise ValueError(f"حقل تجميع غير مدعوم: {key!r}")
    counts: dict[str, int] = {}
    for event in events:
        if key.startswith("payload."):
            payload = event.get("payload")
            inner = key[len("payload."):]
            value = payload.get(inner) if isinstance(payload, Mapping) else None
        else:
            value = event.get(key)
        label = str(value) if value is not None else "بدون_قيمة"
        counts[label] = counts.get(label, 0) + 1
    return dict(sorted(counts.items(), key=lambda item: (-item[1], item[0])))


def bucket_by_interval(
    events: Iterable[Mapping[str, Any]],
    interval_minutes: int,
) -> list[dict]:
    """تجميع زمني في سلال ثابتة — لعرض المعدلات في لوحات 24/52.

    السلة أصلها سقف الأرضية الزمنية: الحدث يعرف بسلة أدق سلة مدتها
    interval_minutes تسبقه. الأحداث بلا زمن مفهوم تُحصى في سلة 'بدون_زمن'
    ولا تختفي — لوحة شفافة أمانة من لوحة تخفي.
    """
    if not isinstance(interval_minutes, int) or interval_minutes <= 0:
        raise ValueError("interval_minutes يجب أن يكون int موجبًا")
    buckets: dict[int, int] = {}
    missing = 0
    for event in events:
        ts = parse_ts(event.get("ts")) if isinstance(event, Mapping) else None
        if ts is None:
            missing += 1
            continue
        floor_minutes = int(ts.timestamp() // (interval_minutes * 60) * interval_minutes * 60)
        buckets[floor_minutes] = buckets.get(floor_minutes, 0) + 1
    series = [
        {"bucket_epoch": bucket, "count": count}
        for bucket, count in sorted(buckets.items())
    ]
    if missing:
        series.append({"bucket_epoch": "بدون_زمن", "count": missing})
    return series


def page_of(
    events: Sequence[Mapping[str, Any]],
    page: int,
    page_size: int,
) -> tuple[list, dict]:
    """صفحة ثابتة من قائمة مرتبة مسبقًا — التصفيح عرض لا استعلام جديد.

    يعيد (عناصر الصفحة، وصف) حيث الوصف فيه has_next/has_prev/total_pages
    حتى لا تحسب الواجهة الترقيم بنفسها وتخطئ. page وpage_size يبدآن من 1.
    """
    if page < 1 or page_size < 1:
        raise ValueError("التصفح يبدأ من صفحة 1 بحجم 1 على الأقل")
    total = len(events)
    total_pages = (total + page_size - 1) // page_size if total else 0
    start = (page - 1) * page_size
    slice_ = list(events[start: start + page_size])
    return slice_, {
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": total_pages,
        "has_prev": page > 1,
        "has_next": page < total_pages,
    }
