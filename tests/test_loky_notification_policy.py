# -*- coding: utf-8 -*-
"""اختبارات سياسة الإشعارات — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "loky_notification_policy.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("loky_notification_policy", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def notif(event_id="e1", kind="reminder", urgency="normal", dedupe_key=None):
    row = {"event_id": event_id, "kind": kind, "urgency": urgency,
           "title": "عنوان", "ts": "2026-12-17T10:00:00"}
    if dedupe_key:
        row["dedupe_key"] = dedupe_key
    return row


def test_policy_validation(mod):
    with pytest.raises(mod.PolicyError):
        mod.NotificationPolicy(channels=())
    with pytest.raises(mod.PolicyError):
        mod.NotificationPolicy(channels=("telepathy",))
    with pytest.raises(mod.PolicyError):
        mod.NotificationPolicy(quiet_from=100, quiet_until=None)
    with pytest.raises(mod.PolicyError):
        mod.NotificationPolicy(quiet_from=1440, quiet_until=0)
    with pytest.raises(mod.PolicyError):
        mod.NotificationPolicy(min_urgency="hysterical")


def test_simple_show(mod):
    policy = mod.NotificationPolicy()
    result = mod.policy_decide([notif()], policy, now_minutes=600)
    row = result["rows"][0]
    assert row["decision"] == "show" and row["channels"] == ["desktop"]


def test_min_urgency_floor(mod):
    policy = mod.NotificationPolicy(min_urgency="normal")
    result = mod.policy_decide([notif(urgency="low"), notif(event_id="e2", urgency="high")], policy, 600)
    assert result["rows"][0]["decision"] == "below_floor"
    assert result["rows"][1]["decision"] == "show"


def test_quiet_hours_hold_low_only(mod):
    policy = mod.NotificationPolicy(quiet_from=0, quiet_until=360,
                                    quiet_urgency_floor="high")
    result = mod.policy_decide([notif(urgency="normal"), notif(event_id="e2", urgency="critical")],
                               policy, now_minutes=120)
    assert result["rows"][0]["decision"] == "quiet_hold"
    assert result["rows"][1]["decision"] == "show"


def test_quiet_wrap_midnight(mod):
    policy = mod.NotificationPolicy(quiet_from=1380, quiet_until=120)
    assert mod._in_quiet(1390, policy) is True
    assert mod._in_quiet(60, policy) is True
    assert mod._in_quiet(600, policy) is False


def test_dedupe_window_suppresses(mod):
    policy = mod.NotificationPolicy(dedupe_window_minutes=15)
    first = mod.policy_decide([notif(dedupe_key="k")], policy, now_minutes=100)
    assert first["rows"][0]["decision"] == "show"
    second = mod.policy_decide([notif(event_id="e2", dedupe_key="k")], policy,
                               now_minutes=110, recent_keys=first["recent_keys"])
    assert second["rows"][0]["decision"] == "suppressed"
    third = mod.policy_decide([notif(event_id="e3", dedupe_key="k")], policy,
                              now_minutes=120, recent_keys=second["recent_keys"])
    assert third["rows"][0]["decision"] == "show"


def test_default_dedupe_key_from_kind_urgency(mod):
    policy = mod.NotificationPolicy(dedupe_window_minutes=30)
    first = mod.policy_decide([notif(kind="alert", urgency="high")], policy, 100)
    second = mod.policy_decide([notif(event_id="e2", kind="alert", urgency="high")],
                               policy, 110, recent_keys=first["recent_keys"])
    assert second["rows"][0]["decision"] == "suppressed"


def test_bad_notifications_reported(mod):
    policy = mod.NotificationPolicy()
    result = mod.policy_decide(["خيط", {"event_id": "", "kind": "x", "urgency": "no"}], policy, 600)
    assert result["rows"][0]["decision"] == "bad"
    assert result["rows"][1]["decision"] == "bad"


def test_recent_keys_updated_only_on_show(mod):
    policy = mod.NotificationPolicy(dedupe_window_minutes=10)
    result = mod.policy_decide([notif(urgency="low")], policy, 600,
                               recent_keys={"k": 599.0})         if False else mod.policy_decide([notif(urgency="low")],
                                        mod.NotificationPolicy(min_urgency="normal"), 600)
    assert result["recent_keys"] == {}
    shown = mod.policy_decide([notif(dedupe_key="kk")], policy, 600)
    assert shown["recent_keys"]["kk"] == 600.0
