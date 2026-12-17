# -*- coding: utf-8 -*-
"""اختبارات تصدير البيانات (pytest)."""

import pytest

from modules.core.loky_link_export import ExportBuilder, ExportRow


def row(i: str = "a1", event: str = "sync_ok", fields: dict | None = None) -> ExportRow:
    return ExportRow(i, "2026-02-10", event, fields or {"title": "مثال", "size": "1024"})


def test_csv_line_redacts_sensitive():
    line = row(fields={"title": "سري", "size": "10"}).to_csv_line()
    assert "title=***" in line
    assert "size=10" in line
    assert "سري" not in line


def test_csv_line_no_redact_when_disabled():
    line = row(fields={"title": "عام"}).to_csv_line(frozenset())
    assert "title=عام" in line


def test_builder_header_and_rows():
    b = ExportBuilder()
    text = b.build([row("a", "sync_ok"), row("b", "attachment_upload")])
    lines = text.split("\n")
    assert lines[0] == "id,date,event,fields"
    assert len(lines) == 3
    assert lines[1].startswith("a,2026-02-10,sync_ok")


def test_builder_redact_flag():
    b = ExportBuilder(redact_sensitive=False)
    text = b.build([row(fields={"title": "مرئي"})])
    assert "title=مرئي" in text


def test_sanitizes_separators():
    line = row("x,y", event="e", fields={"body": "سطر\nجديد; آخر"}).to_csv_line(frozenset())
    assert "," not in line.split(",")[0]
    assert "\n" not in line


def test_stats_counts_sorted():
    rows = [row("1", "b"), row("2", "a"), row("3", "b")]
    assert ExportBuilder.stats(rows) == {"a": 1, "b": 2}


def test_builder_cap():
    with pytest.raises(ValueError):
        ExportBuilder().build([row(str(i)) for i in range(50_001)])
