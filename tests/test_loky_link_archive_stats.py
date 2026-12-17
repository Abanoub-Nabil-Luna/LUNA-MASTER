# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لإحصاءات الأرشيف."""
import pytest

from modules.core.loky_link_archive_stats import ArchiveStats

MB = 1024 * 1024


def test_by_month_aggregates_sorted():
    a = ArchiveStats()
    out = a.by_month([("2025-02", 100), ("2025-01", 300), ("2025-02", 50)])
    assert list(out.keys()) == ["2025-01", "2025-02"]
    assert out["2025-02"] == 150


def test_top_conversations_ranking():
    a = ArchiveStats(max_list=2)
    recs = [("c1", 10), ("c3", 500), ("c2", 300), ("c3", 100)]
    top = a.top_conversations(recs)
    assert top == [("c3", 600), ("c2", 300)]


def test_total_bytes():
    a = ArchiveStats()
    assert a.total_bytes([("c1", 10), ("c2", 15)]) == 25
    assert a.total_bytes([]) == 0


def test_cleanup_candidates_threshold_and_exclude():
    a = ArchiveStats(cleanup_candidate_mb=1.0)
    recs = [("big1", 2 * MB), ("small", 0.5 * MB), ("big2", 3 * MB), ("pinned", 5 * MB)]
    cand = a.cleanup_candidates(recs, exclude=["pinned"])
    assert ("big1", 2 * MB) in cand
    assert ("small", 0.5 * MB) not in cand
    assert all(c != "pinned" for c, _ in cand)


def test_summary_line_format():
    a = ArchiveStats()
    recs = [("2025-01", 1 * MB), ("2025-02", int(0.5 * MB))]
    s = a.summary_line(recs)
    assert "1.5 ميجابايت" in s
    assert "2 شهر" in s


def test_validation_errors():
    a = ArchiveStats()
    with pytest.raises(ValueError):
        a.by_month([(" ", 10)])
    with pytest.raises(ValueError):
        a.top_conversations([("c1", -5)])
    with pytest.raises(ValueError):
        ArchiveStats(cleanup_candidate_mb=0)
    with pytest.raises(ValueError):
        ArchiveStats(max_list=0)
