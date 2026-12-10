# -*- coding: utf-8 -*-
"""اختبارات LOKY-140 — مدير الإصدارات الاحترافي."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_release_manager as lrm  # noqa: E402


def make_ready_manager():
    rm = lrm.ReleaseManager()
    rm.set_readiness(tests_passed=True, license_audit_clean=True)
    return rm


def test_feature_identity():
    assert "LOKY-140" in (lrm.__doc__ or "")


def test_semver_bumps():
    rm = make_ready_manager()
    assert rm.current_version == "0.1.0"
    assert rm.bump("patch", "إصلاح بسيط") == "0.1.1"
    assert rm.bump("minor", "ميزة جديدة") == "0.2.0"
    assert rm.bump("major", "كسر توافق") == "1.0.0"


def test_bump_without_reason_rejected():
    rm = make_ready_manager()
    try:
        rm.bump("patch", " ")
        assert False
    except ValueError:
        pass


def test_readiness_gate_blocks_release():
    rm = lrm.ReleaseManager()
    rm.set_readiness(tests_passed=False, license_audit_clean=True)
    try:
        rm.cut_release("minor", "س")
        assert False
    except ValueError as e:
        assert "tests_passed" in str(e)


def test_unreadiness_unset_blocks_release():
    rm = lrm.ReleaseManager()
    try:
        rm.cut_release("minor", "س")
        assert False
    except ValueError:
        pass


def test_full_release_flow_with_changelog():
    rm = make_ready_manager()
    rm.add_changelog("feat", "سجل قرارات", "LOKY-070")
    rm.add_changelog("security", "بوابة جاهزية", None)
    rel = rm.cut_release("minor", "دفعة ميزات")
    assert rel.version == "0.2.0" and len(rel.entries) == 2
    assert rm._pending == []  # المعلق نقل للإصدار
    assert rm.history() == ["0.2.0"]
    md = rm.changelog_markdown(rel)
    assert "## feat" in md and "LOKY-070" in md and "## security" in md


def test_changelog_entry_validation():
    rm = make_ready_manager()
    try:
        rm.add_changelog("نوع_شبح", "س")
        assert False
    except ValueError:
        pass
    try:
        rm.add_changelog("fix", "  ")
        assert False
    except ValueError:
        pass


def test_multiple_releases_history():
    rm = make_ready_manager()
    rm.cut_release("patch", "أول")
    rm.cut_release("patch", "ثانٍ")
    assert rm.history() == ["0.1.1", "0.1.2"]
