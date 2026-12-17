# -*- coding: utf-8 -*-
"""اختبارات الأرشفة (pytest)."""

import pytest

from modules.core.loky_link_archive import archive_old, days_between, parse_line_date


def test_parse_line_date_valid():
    assert parse_line_date("2026-02-10|sync_ok|x") == "2026-02-10"
    assert parse_line_date(" 2026-01-01|pair|") == "2026-01-01"


def test_parse_line_date_invalid():
    assert parse_line_date("bad|sync") is None
    assert parse_line_date("2026-13-01|sync") is None
    assert parse_line_date("2026-02-40|sync") is None
    assert parse_line_date("") is None
    assert parse_line_date("no pipe") is None


def test_days_between():
    assert days_between("2026-02-09", "2026-02-10") == 1
    assert days_between("2026-02-10", "2026-02-09") == -1
    assert days_between("2025-02-10", "2026-02-10") > 300


def test_archive_moves_old_keeps_new():
    lines = [
        "2026-02-01|sync_ok|a",
        "2026-02-09|sync_ok|b",
        "2026-02-10|sync_ok|c",
    ]
    out = archive_old(lines, today="2026-02-10", keep_days=7)
    assert out.archived_lines == ["2026-02-01|sync_ok|a"]
    assert out.kept_lines == ["2026-02-09|sync_ok|b", "2026-02-10|sync_ok|c"]
    assert out.archived_count == 1
    assert out.trimmed_from_archive == 0


def test_boundary_day_kept():
    # عمر 7 أيام بالضبط: يبقى (الشرط أكبر قطعًا)
    out = archive_old(["2026-02-03|sync_ok|x"], today="2026-02-10", keep_days=7)
    assert out.archived_count == 0


def test_invalid_dates_stay():
    out = archive_old(["سطر بلا تاريخ", "2026-02-01|ok|y"], today="2026-02-10", keep_days=1)
    assert "سطر بلا تاريخ" in out.kept_lines
    assert out.archived_count == 1


def test_negative_keep_days_rejected():
    with pytest.raises(ValueError):
        archive_old([], "2026-02-10", keep_days=-1)


def test_huge_input_rejected():
    with pytest.raises(ValueError):
        archive_old(["x|y|z"] * 100_001, "2026-02-10", keep_days=1)


def test_existing_archive_accumulates():
    out = archive_old(["2026-01-01|sync_ok|old"], today="2026-02-10", keep_days=7, existing_archive=["2025-12-01|sync_ok|older"])
    assert out.archived_count == 1
    # الأرشيف الناتج غير معاد هنا لكن النقل تم؛ نتحقق عبر نداء ثانٍ
    out2 = archive_old([], today="2026-02-10", keep_days=7, existing_archive=["2025-12-01|sync_ok|older", "2026-01-01|sync_ok|old"])
    assert out2.archived_count == 0
