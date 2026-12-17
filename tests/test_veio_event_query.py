# -*- coding: utf-8 -*-
"""اختبارات طبقة استعلام أحداث الجلسات — offscreen بالكامل."""
import importlib.util
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_event_query.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_event_query", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def ev(type_="tool.call", session="s1", ts="2026-12-17T10:00:00", text="", payload=None):
    return {"type": type_, "session_id": session, "ts": ts, "text": text, "payload": payload or {}}


def test_parse_ts_accepts_iso_datetime_epoch_and_none(mod):
    assert mod.parse_ts("2026-12-17T10:00:00Z").tzinfo is not None
    naive = datetime(2026, 12, 17, 10, 0, 0)
    assert mod.parse_ts(naive).tzinfo is not None
    assert mod.parse_ts(1766000000).tzinfo is not None
    assert mod.parse_ts(None) is None
    assert mod.parse_ts("ليس زمنًا") is None
    assert mod.parse_ts("") is None


def test_apply_query_filters_by_type_and_session(mod):
    events = [
        ev(type_="tool.call", session="s1"),
        ev(type_="tool.result", session="s1"),
        ev(type_="tool.call", session="s2"),
    ]
    query = mod.EventQuery(event_types=("tool.call",), session_ids=("s1",))
    out, stats = mod.apply_query(events, query)
    assert len(out) == 1 and out[0]["type"] == "tool.call"
    assert stats.filtered_out == 2 and stats.returned == 1


def test_apply_query_time_window_inclusive(mod):
    events = [
        ev(ts="2026-12-17T09:59:59"),
        ev(ts="2026-12-17T10:00:00"),
        ev(ts="2026-12-17T10:30:00"),
        ev(ts="2026-12-17T10:30:01"),
    ]
    query = mod.EventQuery(since="2026-12-17T10:00:00", until="2026-12-17T10:30:00")
    out, _ = mod.apply_query(events, query)
    assert [e["ts"] for e in out] == ["2026-12-17T10:00:00", "2026-12-17T10:30:00"]


def test_apply_query_desc_order_and_pagination(mod):
    events = [ev(ts=f"2026-12-17T10:00:{i:02d}") for i in range(5)]
    query = mod.EventQuery(order="desc", limit=2, offset=1)
    out, stats = mod.apply_query(events, query)
    assert [e["ts"] for e in out] == ["2026-12-17T10:00:03", "2026-12-17T10:00:02"]
    assert stats.order == "desc" and stats.returned == 2


def test_apply_query_text_search_case_insensitive(mod):
    events = [ev(text="تقرير الأداء الشهري"), ev(text="ملاحظة عابرة")]
    out, _ = mod.apply_query(events, mod.EventQuery(text_contains="الأداء"))
    assert len(out) == 1 and "الأداء" in out[0]["text"]


def test_redactor_touches_text_only(mod):
    events = [ev(text="token=ABC123", payload={"secret": "KEEP"})]
    out, _ = mod.apply_query(events, mod.EventQuery(), redactor=lambda t: t.replace("ABC123", "***"))
    assert out[0]["text"] == "token=***"
    assert out[0]["payload"]["secret"] == "KEEP"


def test_malformed_events_are_skipped_not_fatal(mod):
    events = [ev(), "ليس حدثًا", {"type": 42}, None, ev(type_="tool.result")]
    out, stats = mod.apply_query(events, mod.EventQuery())
    assert stats.skipped_malformed == 3
    assert len(out) == 2


def test_validate_query_catches_problems(mod):
    bad = mod.EventQuery(event_types=("BAD TYPE",), order="sideways", limit=-1, offset=-3,
                         since="أمس", until="2026-12-17T10:00:00")
    problems = mod.validate_query(bad)
    assert len(problems) >= 4
    assert mod.validate_query(mod.EventQuery()) == []


def test_apply_query_rejects_invalid_query(mod):
    with pytest.raises(ValueError):
        mod.apply_query([ev()], mod.EventQuery(order="sideways"))


def test_since_after_until_is_invalid(mod):
    query = mod.EventQuery(since="2026-12-17T11:00:00", until="2026-12-17T10:00:00")
    assert mod.validate_query(query)


def test_project_keeps_missing_fields_explicit(mod):
    events = [{"type": "tool.call"}]
    projected = mod.project(events, ("type", "session_id"))
    assert projected == [{"type": "tool.call", "session_id": None}]
    with pytest.raises(ValueError):
        mod.project(events, ())


def test_group_count_sorts_by_count_then_label(mod):
    events = [ev(type_="a"), ev(type_="a"), ev(type_="b"), {"ts": "2026-12-17T10:00:00"}]
    counts = mod.group_count(events, "type")
    assert counts == {"a": 2, "b": 1, "بدون_قيمة": 1}


def test_group_count_supports_payload_inner_fields(mod):
    events = [ev(payload={"tool": "fs"}), ev(payload={"tool": "fs"}), ev(payload={})]
    assert mod.group_count(events, "payload.tool") == {"fs": 2, "بدون_قيمة": 1}


def test_group_count_rejects_unknown_fields(mod):
    with pytest.raises(ValueError):
        mod.group_count([], "custom_field")


def test_bucket_by_interval_shapes_series(mod):
    events = [
        ev(ts="2026-12-17T10:00:00"),
        ev(ts="2026-12-17T10:05:00"),
        ev(ts="2026-12-17T10:59:00"),
        ev(ts="بدون زمن"),
    ]
    series = mod.bucket_by_interval(events, 30)
    counts = {row["bucket_epoch"]: row["count"] for row in series}
    assert sum(counts.values()) == 4
    assert counts.get("بدون_زمن") == 1
    numeric = sorted(c for k, c in counts.items() if k != "بدون_زمن")
    assert numeric == [1, 2]


def test_bucket_rejects_bad_interval(mod):
    with pytest.raises(ValueError):
        mod.bucket_by_interval([], 0)


def test_page_of_boundaries(mod):
    events = list(range(7))
    items, meta = mod.page_of(events, page=3, page_size=3)
    assert items == [6]
    assert meta == {"page": 3, "page_size": 3, "total": 7, "total_pages": 3,
                    "has_prev": True, "has_next": False}
    empty, meta0 = mod.page_of([], page=1, page_size=5)
    assert empty == [] and meta0["total_pages"] == 0


def test_page_rejects_zero_page(mod):
    with pytest.raises(ValueError):
        mod.page_of([1], page=0, page_size=3)


def test_query_never_mutates_source(mod):
    events = [ev(text="أصل")]
    frozen = dict(events[0])
    mod.apply_query(events, mod.EventQuery(text_contains="أصل"))
    mod.project(events, ("type",))
    mod.group_count(events, "type")
    assert events[0] == frozen


def test_stats_counts_are_consistent(mod):
    events = [ev(type_="a"), ev(type_="b"), "شرير"]
    out, stats = mod.apply_query(events, mod.EventQuery(event_types=("a",)))
    assert stats.returned == len(out) == 1
    assert stats.filtered_out == 1 and stats.skipped_malformed == 1
