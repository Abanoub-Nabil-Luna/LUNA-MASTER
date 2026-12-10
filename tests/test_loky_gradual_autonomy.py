# -*- coding: utf-8 -*-
"""اختبارات LOKY-092 — الاستقلال التدريجي."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_gradual_autonomy as lga  # noqa: E402


def test_feature_identity():
    assert "LOKY-092" in (lga.__doc__ or "")


def test_level0_requires_approval_for_writes():
    g = lga.GradualAutonomy()
    assert g.authorize("read")["decision"] == "auto"
    assert g.authorize("modify_file")["decision"] == "needs_approval"


def test_unclassified_action_rejected():
    g = lga.GradualAutonomy()
    try:
        g.authorize("نمط_شبح")
        assert False
    except ValueError:
        pass


def test_irreversible_always_needs_approval():
    g = lga.GradualAutonomy()
    g.set_level(4, "أنا المالك وأصرح بذلك")
    assert g.authorize("irreversible_destructive")["decision"] == "needs_approval"


def test_promotion_after_streak():
    g = lga.GradualAutonomy()
    for _ in range(lga.GradualAutonomy.PROMOTE_STREAK):
        g.record_result("read", True)
    assert g.state.level == 1
    # مستوى 1: التعديل القابل للتراجع (خطر 2) ما زال يحتاج إذنًا
    assert g.authorize("modify_file")["decision"] == "needs_approval"


def test_violation_demotes_and_resets():
    g = lga.GradualAutonomy()
    for _ in range(lga.GradualAutonomy.PROMOTE_STREAK):
        g.record_result("read", True)
    assert g.state.level == 1
    r = g.record_result("modify_file", False, violation=True)
    assert r["event"] == "demoted" and g.state.level == 0 and g.state.streak_ok == 0


def test_failure_breaks_streak_without_demote():
    g = lga.GradualAutonomy()
    for _ in range(5):
        g.record_result("read", True)
    g.record_result("read", False)
    assert g.state.level == 0 and g.state.streak_ok == 0


def test_manual_set_requires_reason():
    g = lga.GradualAutonomy()
    try:
        g.set_level(3, "  ")
        assert False
    except ValueError:
        pass
    g.set_level(3, "قرار مالك موثق")
    assert g.state.level == 3 and g.describe().startswith("المستوى 3")


def test_custom_risk_map_validated():
    try:
        lga.GradualAutonomy(risk_map={"my_action": 9})
        assert False
    except ValueError:
        pass
    g = lga.GradualAutonomy(risk_map={"my_action": 1})
    g.set_level(1, "موافقة")
    assert g.authorize("my_action")["decision"] == "auto"
