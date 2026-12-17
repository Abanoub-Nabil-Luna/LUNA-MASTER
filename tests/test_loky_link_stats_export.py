# -*- coding: utf-8 -*-
"""اختبارات تصدير الإحصائيات — pytest محلي خالص."""

from modules.core.loky_link_stats_export import (
    aggregate_daily,
    arabic_summary,
    merge_daily,
    to_csv,
)


def _events():
    return [
        {"day": "2026-01-01", "kind": "messages"},
        {"day": "2026-01-01", "kind": "messages"},
        {"day": "2026-01-01", "kind": "attachments"},
        {"day": "2026-01-02", "kind": "messages"},
        {"day": "2026-01-02", "kind": "errors"},
        {"day": "bad", "kind": "messages"},
        {"day": "2026-01-03", "kind": "other"},
    ]


def test_aggregate_skips_invalid():
    d = aggregate_daily(_events())
    assert set(d.keys()) == {"2026-01-01", "2026-01-02"}
    assert d["2026-01-01"]["messages"] == 2
    assert d["2026-01-01"]["attachments"] == 1
    assert d["2026-01-02"]["errors"] == 1


def test_csv_output():
    d = aggregate_daily(_events())
    csv_text = to_csv(d)
    lines = csv_text.strip().split("\n")
    assert lines[0] == "day,messages,attachments,errors"
    assert lines[1] == "2026-01-01,2,1,0"
    assert lines[2] == "2026-01-02,1,0,1"


def test_arabic_summary():
    d = aggregate_daily(_events())
    s = arabic_summary(d)
    assert "أجمالي الرسائل: 3" in s
    assert "أجمالي المرفقات: 1" in s
    assert "أجمالي الأخطاء: 1" in s
    assert "2026-01-01" in s
    empty = arabic_summary({})
    assert "أكثر يوم نشاطًا: لا يوجد" in empty


def test_merge_daily():
    a = {"2026-01-01": {"messages": 2, "attachments": 0, "errors": 0}}
    b = {"2026-01-01": {"messages": 1, "attachments": 4, "errors": 0},
         "2026-01-02": {"messages": 0, "attachments": 0, "errors": 9}}
    m = merge_daily(a, b)
    assert m["2026-01-01"]["messages"] == 3
    assert m["2026-01-01"]["attachments"] == 4
    assert m["2026-01-02"]["errors"] == 9
    assert a["2026-01-01"]["messages"] == 2  # الأصل لم يتغير
