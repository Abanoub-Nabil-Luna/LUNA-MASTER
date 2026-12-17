# -*- coding: utf-8 -*-
"""اختبارات أعلام الميزات — pytest محلي خالص."""

from modules.core.loky_link_feature_flags import FeatureFlags


def test_defaults_safe():
    f = FeatureFlags()
    assert f.get("attachments_upload") is False
    assert f.get("quiet_hours") is True
    assert f.get("unknown_flag") is False  # مجهول = مطفأ


def test_set_only_known():
    f = FeatureFlags()
    assert f.set("voice_notes", True) is True
    assert f.get("voice_notes") is True
    assert f.set("made_up", True) is False
    assert f.get("made_up") is False


def test_enable_many():
    f = FeatureFlags()
    ok = f.enable_many(["attachments_upload", "push_notify", "bogus"])
    assert ok == {"attachments_upload", "push_notify"}
    assert f.enabled_count() == 3  # + quiet_hours الافتراضي
    assert f.enabled_count() == 3


def test_snapshot_and_reset():
    f = FeatureFlags({"background_sync": True})
    snap = f.snapshot()
    assert snap["background_sync"] is True
    snap["background_sync"] = False  # النسخة مستقلة
    assert f.get("background_sync") is True
    f.reset()
    assert f.get("background_sync") is False
    assert f.get("quiet_hours") is True
