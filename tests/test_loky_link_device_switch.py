# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لمخطط نقل الجهاز."""
import pytest

from modules.core.loky_link_device_switch import STEPS, DeviceSwitchPlanner


def test_steps_count_and_order():
    assert len(STEPS) == 7
    assert STEPS[0].startswith("أوقف")
    assert STEPS[-1].startswith("ألغِ")


def test_fresh_plan_all_remaining():
    p = DeviceSwitchPlanner().plan(False, False, False)
    assert len(p.done) == 0
    assert len(p.remaining) == 7
    assert p.verified_fingerprint is None


def test_full_backup_marks_middle_steps():
    p = DeviceSwitchPlanner().plan(True, True, True)
    assert STEPS[1] in p.done
    assert STEPS[3] in p.done
    assert p.verified_fingerprint == "verified"
    # المتبقي: إيقاف الخادم وإعادة الإقران
    assert STEPS[0] in p.remaining
    assert STEPS[5] in p.remaining


def test_backup_without_fingerprint_not_verified():
    p = DeviceSwitchPlanner().plan(True, False, False)
    assert STEPS[1] in p.done
    assert STEPS[3] not in p.done
    assert p.verified_fingerprint is None
    ok, msg = DeviceSwitchPlanner().readiness(p)
    assert ok is False and "ناقص" in msg


def test_readiness_ready():
    planner = DeviceSwitchPlanner()
    p = planner.plan(False, False, False)
    # نضيف الخطوات الحرجة يدويًا لمحاكاة اكتمال
    p.done.extend([STEPS[0], STEPS[1], STEPS[3], STEPS[4]])
    ok, msg = planner.readiness(p)
    assert ok is True and msg == "جاهز للنقل"


def test_post_check_counts():
    planner = DeviceSwitchPlanner()
    before = {"conversations": 12, "attachments": 40}
    same = planner.post_check(before, {"conversations": 12, "attachments": 40})
    assert same == []
    lost = planner.post_check(before, {"conversations": 10, "attachments": 45})
    assert lost == ["conversations: 10 < 12"]


def test_step_label_bounds():
    planner = DeviceSwitchPlanner()
    assert planner.step_label(1).startswith("1. ")
    with pytest.raises(ValueError):
        planner.step_label(0)
    with pytest.raises(ValueError):
        planner.step_label(8)
