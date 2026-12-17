# -*- coding: utf-8 -*-
"""اختبارات هضم سجل الربط (pytest)."""

from modules.core.loky_link_digest import DigestEntry, LinkDigestBuilder


def test_basic_digest():
    b = LinkDigestBuilder()
    lines = [
        "2026-02-10|sync_start|ok",
        "2026-02-10|sync_ok|ok",
        "2026-02-10|attachment_upload|img.png",
        "2026-02-11|sync_fail|timeout",
    ]
    out = b.build(lines)
    assert set(out) == {"2026-02-10", "2026-02-11"}
    assert out["2026-02-10"].counts == {"sync_start": 1, "sync_ok": 1, "attachment_upload": 1}
    assert out["2026-02-10"].total == 3
    assert out["2026-02-11"].counts == {"sync_fail": 1}


def test_unknown_events_skipped():
    b = LinkDigestBuilder()
    out = b.build(["2026-02-10|hack|...", "junk line", "2026-02-10|sync_ok|x"])
    assert out["2026-02-10"].counts == {"sync_ok": 1}


def test_bad_dates_skipped():
    b = LinkDigestBuilder()
    out = b.build(["2026-13-40|sync_ok|x", "2026-02-10|sync_ok|y", "not-a-date|sync_ok|z"])
    assert set(out) == {"2026-02-10"}


def test_max_lines_enforced():
    b = LinkDigestBuilder(max_lines=3)
    try:
        b.build(["2026-02-10|sync_ok|x"] * 4)
        raise AssertionError("كان يجب رفع ValueError")
    except ValueError:
        pass


def test_compare_days():
    a = DigestEntry("2026-02-10", {"sync_ok": 5, "sync_fail": 1})
    bb = DigestEntry("2026-02-11", {"sync_ok": 3, "pair": 2})
    diff = LinkDigestBuilder.compare(a, bb)
    assert diff == {"pair": 2, "sync_fail": -1, "sync_ok": -2}


def test_line_fingerprint_stable():
    f1 = LinkDigestBuilder.line_fingerprint("2026-02-10|sync_ok|x")
    f2 = LinkDigestBuilder.line_fingerprint("2026-02-10|sync_ok|x")
    f3 = LinkDigestBuilder.line_fingerprint("2026-02-10|sync_ok|y")
    assert f1 == f2 and f1 != f3 and len(f1) == 12


def test_to_text_sorted_and_empty():
    assert LinkDigestBuilder.to_text({}) == "لا بنود"
    b = LinkDigestBuilder()
    entries = b.build(["2026-02-11|pair|p", "2026-02-10|sync_ok|s"])
    text = LinkDigestBuilder.to_text(entries)
    lines = text.split("\n")
    assert lines[0].startswith("2026-02-10")
    assert lines[1].startswith("2026-02-11")
