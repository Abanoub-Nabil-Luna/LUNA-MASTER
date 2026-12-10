# -*- coding: utf-8 -*-
"""اختبارات LOKY-057 — مدير الحقوق والمصادر."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_source_rights as lsr  # noqa: E402


def make_manager():
    m = lsr.SourceRightsManager()
    m.register(lsr.Source("s1", "مكتبة أ", license="MIT"))
    m.register(lsr.Source("s2", "مكتبة ب", license="GPL-3.0"))
    m.register(lsr.Source("s3", "مذكرة داخلية"))
    m.register(lsr.Source("s4", "مكتبة ج", license="Custom-1.0"))
    return m


def test_feature_identity():
    assert "LOKY-057" in (lsr.__doc__ or "")


def test_mit_allows_everything():
    m = make_manager()
    for use in (lsr.USE_QUOTE, lsr.USE_EMBED, lsr.USE_REDISTRIBUTE):
        assert m.check_use("s1", use)["allowed"] is True


def test_gpl_reference_only():
    m = make_manager()
    assert m.check_use("s2", lsr.USE_QUOTE)["allowed"] is True
    r = m.check_use("s2", lsr.USE_EMBED)
    assert r["allowed"] is False and "مرجعية" in r["reason"]


def test_proprietary_source():
    m = make_manager()
    assert m.check_use("s3", lsr.USE_EMBED)["allowed"] is True
    m.register(lsr.Source("s3b", "خاص بقيود", allowed_uses=[lsr.USE_QUOTE]))
    assert m.check_use("s3b", lsr.USE_EMBED)["allowed"] is False


def test_unclassified_license_blocks():
    m = make_manager()
    r = m.check_use("s4", lsr.USE_QUOTE)
    assert r["allowed"] is False and "قرارًا" in r["reason"]


def test_unknown_use_and_duplicate_rejected():
    m = make_manager()
    try:
        m.check_use("s1", "بيع")
        assert False
    except ValueError:
        pass
    try:
        m.register(lsr.Source("s1", "مكرر", license="MIT"))
        assert False
    except ValueError:
        pass


def test_embeddable_and_unclassified_lists():
    m = make_manager()
    assert m.embeddable_sources() == ["s1"]
    assert m.unclassified() == ["s4"]


def test_audit_shape():
    rep = make_manager().audit()
    assert rep["total"] == 4
    assert rep["by_license"]["MIT"] == 1
    assert rep["reference_only"] == ["s2"]
