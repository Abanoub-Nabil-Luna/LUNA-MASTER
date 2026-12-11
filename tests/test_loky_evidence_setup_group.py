# -*- coding: utf-8 -*-
"""
أدلة تنفيذ آخر ست ميزات كانت في حالة needs_setup (خارج مجموعات LOKY 1-11).

كل اختبار يشغّل نواة البروتوكول المحلية فعليًا بدون شبكة وبدون أجهزة خارجية:
- LOKY-011: تقرير جاهزية الكاميرا الصادق + بوابة الميزة.
- LOKY-066: طبقة التحكم الأصلية في عناصر الشاشة (UIA) — التوفّر وغسل الأسرار.
- LOKY-085: وضع القيادة الصوتية الكامل — VAD مظروف الطاقة + قواعد الأمر.
- LOKY-105: دمج الإشارات مع الكلام داخل نافذة زمنية.
- LOKY-118: استوديو الصوت الذكي — مسارات/مقاطع وكشف التداخل.
- LOKY-126: مختبر المؤثرات الصوتية — سلاسل مؤثرات بمدى مُتحقَّق.

الميزات دي تنفيذها كامل محليًا؛ الاستخدام الحقيقي (مايك/كاميرا/توليد صوت) بيتحقق على جهاز Windows.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for _p in (str(REPO), str(CORE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import loky_windows_native as native  # noqa: E402
from loky_group2 import GroupTwoServices  # noqa: E402
from loky_group10 import GroupTenServices  # noqa: E402
from loky_group11 import GroupElevenServices  # noqa: E402


# ------------------------------------------------- LOKY-011

def _loky_011(tmp, _root=None):
    services = GroupTwoServices(tmp)
    report = services.camera_capability()
    assert isinstance(report["available"], bool)
    assert report["message"]
    if not report["available"]:
        assert "opencv" in report["message"].lower()
    services.set_enabled("spatial_camera", False)
    with pytest.raises(RuntimeError):
        services.camera_capability()


# ------------------------------------------------- LOKY-066

def _loky_066(tmp, _root=None):
    available, reason = native.is_available()
    assert isinstance(available, bool) and reason
    redacted = native._redact_sensitive_ui_text("الاتصال تم بـ api_key = sk-secret123456789 معادلة")
    assert redacted == "[نص حساس محجوب]"
    plain = native._redact_sensitive_ui_text("نص عادي بدون أسرار")
    assert plain == "نص عادي بدون أسرار"
    with pytest.raises(native.WindowsNativeError):
        native._require_gate("mouse_keyboard", "نقر عنصر")


# ------------------------------------------------- LOKY-085

def _loky_085(tmp, _root=None):
    services = GroupElevenServices(tmp)
    with pytest.raises(ValueError):
        services.feed_audio_envelope([0.9, 0.8, 0.7])
    config = services.configure_voice_mode("لونا", energy_threshold=0.35, min_segment=3)
    assert config["wake_word"] == "لونا"
    envelope = services.feed_audio_envelope(
        [0.1, 0.9, 0.8, 0.7, 0.1, 0.2, 0.9, 0.8, 0.9, 0.1])
    assert envelope["speech_detected"] is True
    assert len(envelope["segments"]) == 2
    assert envelope["segments"][0]["start"] == 1 and envelope["segments"][0]["end"] == 3

    rejected = services.match_voice_command("مرحبا صباح الخير")
    assert rejected["accepted"] is False and "لونا" in rejected["reason"]
    no_verb = services.match_voice_command("لونا الشمس جميلة")
    assert no_verb["accepted"] is False and "الفعل" in no_verb["reason"]
    accepted = services.match_voice_command("لونا افتح المتصفح")
    assert accepted["accepted"] is True
    assert accepted["intent"] == "open" and accepted["target"] == "المتصفح"
    assert accepted["mode"] == "plan_only"
    report = services.voice_mode_report()
    assert report["config"]["wake_word"] == "لونا" and len(report["recent_commands"]) == 1


# ------------------------------------------------- LOKY-105

def _loky_105(tmp, _root=None):
    services = GroupElevenServices(tmp)
    token = services.register_gesture_token("thumbs_up")
    assert token == {"token": "thumbs_up", "meaning": "confirm"}
    with pytest.raises(ValueError):
        services.register_gesture_token("wave_hello")

    fused = services.fuse("point_center", 10.0, "افتح ده", 10.5)
    assert fused["fused"] is True
    assert fused["intent"].startswith("target_center:")
    assert 0.0 < fused["confidence"] <= 0.95

    apart = services.fuse("point_center", 10.0, "افتح ده", 20.0)
    assert apart["fused"] is False and "الزمنية" in apart["reason_ar"]

    not_pointing = services.fuse("thumbs_up", 10.0, "شكرًا لونا", 10.2)
    assert not_pointing["fused"] is False

    assert len(services.fusion_history()) == 3


# ------------------------------------------------- LOKY-118

def _loky_118(tmp, _root=None):
    services = GroupTenServices(tmp)
    with pytest.raises(ValueError):
        services.create_audio_project("بودكاست", sample_rate=12345)
    project = services.create_audio_project("بودكاست لونّا", sample_rate=44100)
    assert project["id"] == 1 and project["clips"] == []

    with pytest.raises(KeyError):
        services.add_clip(99, 1, "مقدمة", 0.0, 5.0)
    clip = services.add_clip(1, 1, "مقدمة", 0.0, 10.0)
    assert clip["end_s"] == 10.0
    with pytest.raises(ValueError):
        services.add_clip(1, 1, "متداخل", 5.0, 3.0)
    guest = services.add_clip(1, 2, "ضيف", 5.0, 3.0)
    assert guest["track"] == 2
    with pytest.raises(ValueError):
        services.add_clip(1, 1, "بداية سالبة", -1.0, 2.0)

    plan = services.edit_plan(1)
    assert plan["mode"] == "plan_only"
    assert plan["timeline_s"] == 10.0
    assert [c["name"] for c in plan["clips"]] == ["مقدمة", "ضيف"]


# ------------------------------------------------- LOKY-126

def _loky_126(tmp, _root=None):
    services = GroupTenServices(tmp)
    with pytest.raises(ValueError):
        services.design_chain("فاضية", [])
    with pytest.raises(ValueError):
        services.design_chain("مجهولة", [{"kind": "bitcrusher"}])
    with pytest.raises(ValueError):
        services.design_chain("خارج المدى", [{"kind": "gain", "gain_db": 99.0}])

    chain = services.design_chain("بودكاست ناعم", [
        {"kind": "gain", "gain_db": -6.0},
        {"kind": "compressor", "ratio": 4.0},
        {"kind": "eq", "freq_hz": 3000.0, "gain_db": 2.0},
    ])
    assert chain["id"] == 1 and len(chain["effects"]) == 3
    assert chain["effects"][0] == {"kind": "gain", "gain_db": -6.0}

    report = services.effects_report()
    assert report["chains"] == 1
    assert report["mode"] == "plan_only"
    assert set(report["by_kind"]) == {"compressor", "eq", "gain"}


EXERCISES = {
    "LOKY-011": _loky_011,
    "LOKY-066": _loky_066,
    "LOKY-085": _loky_085,
    "LOKY-105": _loky_105,
    "LOKY-118": _loky_118,
    "LOKY-126": _loky_126,
}


@pytest.mark.parametrize("loky_id", sorted(EXERCISES))
def test_setup_group_catalog_feature_exercised(tmp_path, loky_id):
    EXERCISES[loky_id](tmp_path, None)
