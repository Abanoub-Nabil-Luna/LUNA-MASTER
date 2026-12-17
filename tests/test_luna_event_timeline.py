"""اختبارات فهرس الخط الزمني (النظام 7): تحليل التواريخ، الشذوذ، المدى، والعرض الحتمي."""

from datetime import date, timedelta

import pytest

from modules.core.luna_event_timeline import (
    EventRecord,
    EventTimeline,
    TimelineError,
    parse_date_loose,
    render_timeline,
)


class FakeClock:
    def __init__(self, start: int = 1000) -> None:
        self.now = start

    def __call__(self) -> int:
        return self.now


def _timeline(**kwargs):
    clock = FakeClock()
    return EventTimeline(clock_ms=clock, **kwargs), clock


def _add(timeline, title="حدث", event_date="2025-01-05", **kwargs):
    return timeline.add(title, event_date, **kwargs)


# -- تحليل التواريخ --------------------------------------------------------

def test_parse_date_loose_accepts_only_declared_formats():
    assert parse_date_loose("2025-01-05") == date(2025, 1, 5)
    assert parse_date_loose("2025/1/5") == date(2025, 1, 5)
    assert parse_date_loose("2025-01-05T10:30:00Z") == date(2025, 1, 5)
    assert parse_date_loose("2025-01-05 10:30") == date(2025, 1, 5)
    assert parse_date_loose("٢٠٢٥-٠١-٠٥") == date(2025, 1, 5)  # أرقام عربية-هندية
    assert parse_date_loose(date(2025, 1, 5)) == date(2025, 1, 5)


def test_parse_date_loose_rejects_year_only_and_garbage():
    # فلسفة لا-تخمين: سنة بلا شهر/يوم = غير متاح.
    assert parse_date_loose("2025") is None
    assert parse_date_loose("2025-01") is None
    assert parse_date_loose("خمسة يناير") is None
    assert parse_date_loose("2025-13-40") is None  # قيم غير صالحة
    assert parse_date_loose("") is None
    assert parse_date_loose(None) is None
    assert parse_date_loose(20250105) is None


# -- الإضافة والشذوذ --------------------------------------------------------

def test_add_requires_parseable_event_date():
    timeline, _ = _timeline()
    with pytest.raises(TimelineError) as missing:
        timeline.add("حدث", None)
    assert missing.value.reason == "event_date_required"
    with pytest.raises(TimelineError) as unparseable:
        timeline.add("حدث", "2025")  # سنة فقط = غير مؤهل للوقوع
    assert unparseable.value.reason == "event_date_required"


def test_add_publish_unparseable_is_flagged_not_rejected():
    timeline, _ = _timeline()
    record = timeline.add("حدث", "2025-01-05", publish_date_raw="منشور-قريبًا")
    assert record.publish_date is None
    assert record.anomalies == ("publish_unparseable",)


def test_publish_precedes_event_beyond_tolerance_is_flagged():
    timeline, _ = _timeline()
    record = timeline.add("حدث", "2025-01-10", publish_date_raw="2025-01-05")
    assert "publish_precedes_event" in record.anomalies
    # ضمن السماحية (يومان): بلا وسم.
    ok = timeline.add("ضمن-السماحية", "2025-01-10", publish_date_raw="2025-01-08")
    assert "publish_precedes_event" not in ok.anomalies


def test_publish_delay_over_year_is_flagged():
    timeline, _ = _timeline()
    record = timeline.add("متأخر", "2023-01-01", publish_date_raw="2024-06-01")
    assert "publish_delay_over_year" in record.anomalies


def test_duplicate_key_is_title_plus_event_date():
    timeline, _ = _timeline()
    first = timeline.add("نفس-العنوان", "2025-01-05")
    with pytest.raises(TimelineError) as dup:
        timeline.add("نفس-العنوان", "2025/1/5")  # نفس التاريخ بصيغة أخرى
    assert dup.value.reason == "duplicate_event"
    # عنوان مختلف أو تاريخ مختلف = سجل جديد.
    other_title = timeline.add("عنوان-آخر", "2025-01-05")
    other_date = timeline.add("نفس-العنوان", "2025-02-05")
    assert other_title.event_id != first.event_id
    assert other_date.event_id != first.event_id


def test_monotonic_ids_and_stamps():
    timeline, clock = _timeline()
    a = _add(timeline, "أ")
    clock.now = 5000
    b = _add(timeline, "ب")
    assert a.event_id == "evt-000001" and b.event_id == "evt-000002"
    assert a.created_at_ms == 1000 and b.created_at_ms == 5000


def test_event_record_rejects_malformed_direct_construction():
    with pytest.raises(TimelineError):
        EventRecord(
            event_id="BAD", title="x", event_date=date(2025, 1, 1),
            publish_date=None, anomalies=(),
        )
    with pytest.raises(TimelineError):
        EventRecord(
            event_id="evt-1", title="", event_date=date(2025, 1, 1),
            publish_date=None, anomalies=(),
        )
    with pytest.raises(TimelineError) as bad_anomalies:
        EventRecord(
            event_id="evt-1", title="x", event_date=date(2025, 1, 1),
            publish_date=None, anomalies=["not-tuple"],
        )
    assert bad_anomalies.value.reason == "anomalies_invalid"


# -- المدى والقِدَم ---------------------------------------------------------

def _seed(timeline):
    timeline.add("قديم", "2024-01-01")
    timeline.add("وسط", "2024-06-15")
    timeline.add("جديد", "2025-01-05")


def test_range_query_inclusive_and_sorted():
    timeline, _ = _timeline()
    _seed(timeline)
    result = timeline.range_query("2024-06-01", "2025-01-31")
    assert [r.title for r in result] == ["وسط", "جديد"]
    # الشمول عند الحدود.
    edges = timeline.range_query("2024-01-01", "2024-01-01")
    assert [r.title for r in edges] == ["قديم"]
    with pytest.raises(TimelineError) as order:
        timeline.range_query("2025-01-01", "2024-01-01")
    assert order.value.reason == "range_order_invalid"
    with pytest.raises(TimelineError) as bad:
        timeline.range_query("غير-تاريخ", "2025-01-01")
    assert bad.value.reason == "range_date_invalid"


def test_staleness_measures_event_date_not_publish():
    timeline, _ = _timeline()
    _seed(timeline)
    stale = timeline.staleness(now="2025-06-01", max_age_days=200)
    # من 2024-01-01: عمر ~517 يومًا؛ من 2024-06-15: ~351 يومًا.
    assert [r.title for r in stale] == ["قديم", "وسط"]
    fresh = timeline.staleness(now="2025-06-01", max_age_days=365)
    assert [r.title for r in fresh] == ["قديم"]
    with pytest.raises(TimelineError) as bad_age:
        timeline.staleness(now="2025-06-01", max_age_days=0)
    assert bad_age.value.reason == "max_age_invalid"


# -- التجميع والسعة ----------------------------------------------------------

def test_group_by_month_deterministic():
    timeline, _ = _timeline()
    timeline.add("أ", "2024-01-05")
    timeline.add("ب", "2024-01-20")
    timeline.add("ج", "2024-02-01")
    assert timeline.group_by_month() == {"2024-01": 2, "2024-02": 1}


def test_capacity_fails_closed_without_eviction():
    timeline, _ = _timeline(max_events=2)
    timeline.add("أ", "2024-01-01")
    timeline.add("ب", "2024-01-02")
    with pytest.raises(TimelineError) as full:
        timeline.add("ج", "2024-01-03")
    assert full.value.reason == "capacity_full"
    assert timeline.size == 2  # لا طرد صامت للتاريخ
    with pytest.raises(TimelineError):
        EventTimeline(max_events=0)


def test_summary_and_unknown_lookup():
    timeline, _ = _timeline()
    _seed(timeline)
    timeline.add("موسوم", "2024-01-01", publish_date_raw="2023-01-01")
    summary = timeline.summary()
    assert summary["total"] == 4
    assert summary["anomalous"] == 1
    assert summary["earliest"] == date(2024, 1, 1)
    assert summary["latest"] == date(2025, 1, 5)
    with pytest.raises(TimelineError) as unknown:
        timeline.get_by_id("evt-999999")
    assert unknown.value.reason == "event_unknown"


# -- العرض النصي الحتمي -------------------------------------------------------

def test_render_timeline_deterministic_with_arabic_marks():
    timeline, _ = _timeline()
    a = timeline.add("مؤتمر-الذكاء", "2025-03-10", publish_date_raw="2025-03-12")
    b = timeline.add("تقرير-متأخر", "2024-01-01", publish_date_raw="2025-06-01")
    c = timeline.add("بيانات-فاسدة", "2025-05-01", publish_date_raw="نص-غير-تاريخ")
    rendered = render_timeline([a, b, c])
    again = render_timeline([c, b, a])  # الترتيب في المدخلات لا يغير النتيجة
    assert rendered == again
    assert rendered.startswith("الخط الزمني — الأحداث: 3")
    assert "[نشر: 2025-03-12]" in rendered
    assert "[نشر: غير-متاح]" in rendered
    assert "!تأخير-نشر-سنة" in rendered
    assert "!نشر-غير-مقروء" in rendered
    # الفرز زمني: 2024 قبل 2025-03 قبل 2025-05.
    assert rendered.index("تقرير-متأخر") < rendered.index("مؤتمر-الذكاء") < rendered.index("بيانات-فاسدة")


def test_render_timeline_flags_future_events():
    timeline, _ = _timeline()
    record = timeline.add("قمة-قادمة", "2030-01-01")
    rendered = render_timeline([record], now="2025-06-01")
    assert "!حدث-مستقبلي" in rendered
    # نفس السجل بلا now: لا وسم مستقبل.
    assert "!حدث-مستقبلي" not in render_timeline([record])


# -- توسعات حدية (دفعة w5 التكميلية) -----------------------------------------

def test_datetime_prefix_with_invalid_calendar_is_none():
    assert parse_date_loose("2025-13-05T10:00:00Z") is None
    assert parse_date_loose("2025-02-30T00:00:00") is None
    assert parse_date_loose("2025-01-05T") is None  # بادئة ناقصة


def test_add_accepts_datetime_strings_for_event_date():
    timeline, _ = _timeline()
    record = timeline.add("حدث", "2025-01-05T14:30:00Z", publish_date_raw="2025/1/6")
    assert record.event_date == date(2025, 1, 5)
    assert record.publish_date == date(2025, 1, 6)


def test_staleness_boundary_exactly_at_cutoff_is_fresh():
    timeline, _ = _timeline()
    timeline.add("على-الحد", "2024-11-13")
    # الآن 2025-06-01 ناقص 200 يوم = 2024-11-13 بالضبط: ليس أقدم من الحد.
    stale = timeline.staleness(now="2025-06-01", max_age_days=200)
    assert len(stale) == 0
    # يوم إضافي واحد يدفعه للقِدم.
    stale2 = timeline.staleness(now="2025-06-02", max_age_days=200)
    assert [r.title for r in stale2] == ["على-الحد"]


def test_range_same_start_end_and_single_day():
    timeline, _ = _timeline()
    timeline.add("واحد", "2024-05-05")
    timeline.add("خارج", "2024-05-06")
    same = timeline.range_query("2024-05-05", "2024-05-05")
    assert [r.title for r in same] == ["واحد"]


def test_renderer_empty_list_and_anomalies_ordering():
    assert render_timeline([]).startswith("الخط الزمني — الأحداث: 0")
    timeline, _ = _timeline()
    timeline.add("متأخر-أ", "2024-01-01", publish_date_raw="2025-06-01")
    timeline.add("متأخر-ب", "2024-02-01", publish_date_raw="2025-06-01")
    flagged = timeline.anomalies()
    assert [r.title for r in flagged] == ["متأخر-أ", "متأخر-ب"]  # ترتيب زمني


def test_titles_are_case_sensitive_distinct_records():
    timeline, _ = _timeline()
    a = timeline.add("Event", "2025-01-05")
    b = timeline.add("event", "2025-01-05")
    assert a.event_id != b.event_id
    assert timeline.size == 2


def test_note_and_source_limits_enforced():
    timeline, _ = _timeline()
    long_source = "s" * 300
    record = timeline.add("حدث", "2025-01-05", source=long_source)
    assert record.source == long_source
    from modules.core.luna_event_timeline import MAX_NOTE_LENGTH, MAX_SOURCE_LENGTH
    with pytest.raises(TimelineError):
        timeline.add("حدث", "2025-01-05", source="s" * (MAX_SOURCE_LENGTH + 1))
    with pytest.raises(TimelineError):
        timeline.add("حدث", "2025-01-05", note="ن" * (MAX_NOTE_LENGTH + 1))


def test_render_timeline_rejects_malformed_input():
    with pytest.raises(TimelineError) as not_list:
        render_timeline("nope")
    assert not_list.value.reason == "records_not_list"
    with pytest.raises(TimelineError) as bad_item:
        render_timeline([{"event_id": "evt-1"}])
    assert bad_item.value.reason == "record_not_event"

