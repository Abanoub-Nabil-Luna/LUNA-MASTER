# -*- coding: utf-8 -*-
"""اختبارات CAP-background_voice — استماع خلفي (بدون ميكروفون ولا نماذج حقيقية)."""
from __future__ import annotations

import struct
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
VOICE = REPO / "modules" / "voice"
for p in (str(REPO), str(VOICE)):
    if p not in sys.path:
        sys.path.insert(0, p)

import luna_background_voice as bgv  # noqa: E402


def loud_frame(level: int = 8000) -> bytes:
    return struct.pack("<40h", *([level] * 40))


def quiet_frame(level: int = 50) -> bytes:
    return struct.pack("<40h", *([level] * 40))


def fresh_listener() -> bgv.BackgroundListener:
    return bgv.BackgroundListener(
        vad=bgv.EnergyVAD(window=3, hangover=4, floor=bgv.AdaptiveNoiseFloor(floor=100.0)),
        machine=bgv.WakeStateMachine(patience_frames=3, min_command_frames=1,
                                     max_command_frames=50, cooldown_frames=2),
    )


def test_feature_identity():
    assert bgv.FEATURE_ID == "CAP-background_voice"
    assert bgv.FEATURE_NAME == "الكلام دون فتح الواجهة"
    assert "CAP-background_voice" in (bgv.__doc__ or "")


def test_normalize_arabic_variants():
    assert bgv.normalize_wake_text("لُونَة") == bgv.normalize_wake_text("لونة")
    assert bgv.normalize_wake_text("ألوان") != bgv.normalize_wake_text("لونا")
    assert bgv.normalize_wake_text("  Hey   LUNA ") == "hey luna"
    assert bgv.transcript_contains_wake("يا لُونَة افتح المتصفح")


def test_transcript_wake_matches_variants():
    assert bgv.transcript_contains_wake("صباح الخير يا لونا")
    assert bgv.transcript_contains_wake("مرحبا لونة شغلي البرنامج")
    assert bgv.transcript_contains_wake("hey luna open the app")
    assert not bgv.transcript_contains_wake("الوان جميلة في الصورة")
    assert not bgv.transcript_contains_wake("بلونة واحدة قهوة")
    assert not bgv.transcript_contains_wake("")


def test_frame_rms_pure_python():
    assert bgv.frame_rms(b"") == 0.0
    assert bgv.frame_rms(struct.pack("<2h", 100, 100)) == 100.0
    assert bgv.frame_rms(loud_frame()) > bgv.frame_rms(quiet_frame())


def test_vad_ignores_quiet_and_detects_speech():
    vad = bgv.EnergyVAD(window=3, hangover=2, floor=bgv.AdaptiveNoiseFloor(floor=100.0))
    for _ in range(5):
        assert vad.is_speech(quiet_frame()) is False
    assert vad.is_speech(loud_frame()) is True


def test_noise_floor_adapts_to_quiet_levels():
    floor = bgv.AdaptiveNoiseFloor(floor=1000.0)
    for _ in range(50):
        floor.update(120.0, is_speech=False)
    assert floor.floor < 300.0
    for _ in range(10):
        floor.update(9000.0, is_speech=True)
    assert floor.floor < 300.0


def test_state_machine_full_cycle():
    machine = bgv.WakeStateMachine(patience_frames=2, min_command_frames=1,
                                   max_command_frames=50, cooldown_frames=3)
    assert machine.on_speech_frame() == bgv.EVENT_WAKE
    assert machine.on_speech_frame() == "capturing"
    assert machine.on_silence_frame() == "capturing"
    assert machine.on_silence_frame() == bgv.EVENT_COMMAND
    assert machine.state == "cooldown"


def test_command_too_short_is_honest():
    machine = bgv.WakeStateMachine(patience_frames=2, min_command_frames=5)
    machine.on_speech_frame()
    machine.on_speech_frame()
    assert machine.finish("endpoint") == "command_too_short"


def test_max_command_length_stops_capture():
    machine = bgv.WakeStateMachine(min_command_frames=1, max_command_frames=3)
    machine.on_speech_frame()
    for _ in range(3):
        machine.on_speech_frame()
    assert machine.state == "cooldown"


def test_cooldown_prevents_immediate_retrigger():
    machine = bgv.WakeStateMachine(patience_frames=1, min_command_frames=1, cooldown_frames=4)
    machine.on_speech_frame()
    machine.finish("endpoint")
    for _ in range(4):
        assert machine.on_speech_frame() != bgv.EVENT_WAKE
    assert machine.on_speech_frame() == bgv.EVENT_WAKE


def test_listener_emits_wake_and_command_events():
    listener = fresh_listener()
    events = []
    for _ in range(3):
        events += listener.process(quiet_frame())
    assert events == []
    events += listener.process(loud_frame())
    assert events and events[0]["event"] == bgv.EVENT_WAKE
    for _ in range(4):
        events += listener.process(loud_frame())
    for _ in range(6):
        events += listener.process(quiet_frame())
    kinds = [e["event"] for e in events]
    assert bgv.EVENT_COMMAND in kinds


def test_listener_wake_via_transcript_without_model():
    listener = fresh_listener()
    for _ in range(4):
        listener.process(quiet_frame())
    events = listener.process(loud_frame(), transcript="يا لونا افتح المتصفح")
    assert events[0]["event"] == bgv.EVENT_WAKE
    assert events[0]["via"] == "transcript"


def test_listener_wake_via_model_score():
    listener = fresh_listener()
    for _ in range(4):
        listener.process(quiet_frame())
    events = listener.process(loud_frame(), wake_score=0.93)
    assert events[0]["event"] == bgv.EVENT_WAKE
    assert events[0]["via"] == "model"
    assert listener.detect_wake_by_model(0.2) is False
    assert listener.detect_wake_by_model(None) is False


def test_deps_available_reflects_loaders():
    assert bgv.deps_available(lambda: object(), lambda: None) == {
        "openwakeword": True, "vosk": False}
    def raising():
        raise ImportError("missing")
    assert bgv.deps_available(raising, raising) == {
        "openwakeword": False, "vosk": False}


def test_run_loop_without_deps_is_honest():
    out = bgv.run_background_loop(lambda: iter([]), lambda: None, lambda: None, lambda e: None)
    assert out["state"] == bgv.STATE_NEEDS_SETUP
    assert out["setup_guide"] == bgv.SETUP_GUIDE
    def raising():
        raise ImportError("x")
    out2 = bgv.run_background_loop(lambda: iter([]), raising, raising, lambda e: None)
    assert out2["state"] == bgv.STATE_NEEDS_SETUP


def test_run_loop_with_fake_stream_processes_events():
    def fake_oww():
        return object()

    def fake_vosk():
        return object()

    def stream():
        for _ in range(4):
            yield {"frame": quiet_frame()}
        yield {"frame": loud_frame(), "wake_score": 0.9}
        for _ in range(4):
            yield {"frame": loud_frame()}
        for _ in range(16):
            yield {"frame": quiet_frame()}

    received = []
    out = bgv.run_background_loop(stream, fake_oww, fake_vosk, received.append)
    assert out["state"] == bgv.STATE_OK
    assert out["events_emitted"] == len(received) > 0
    assert any(e["event"] == bgv.EVENT_WAKE for e in received)
    assert any(e["event"] == bgv.EVENT_COMMAND for e in received)
    assert out["snapshot"]["state"] in {"idle", "cooldown"}


def test_run_loop_stream_failure_is_reported():
    def broken_stream():
        raise OSError("mic unavailable")
        yield
    out = bgv.run_background_loop(broken_stream, lambda: object(), lambda: None, lambda e: None)
    assert out["state"] == "error_stream_failed"


def test_setup_guide_does_not_install_the_entire_optional_bundle():
    guide = " ".join(bgv.SETUP_GUIDE)
    assert "requirements-optional.txt" not in guide
    assert "sounddevice موجود في requirements.txt" in guide
    assert "stream/model adapter" in guide
    assert "openwakeword vosk" in guide


def test_background_voice_module_is_explicit_about_injected_adapters():
    module_doc = bgv.__doc__ or ""
    assert "وليس مستمع ميكروفون مكتملًا" in module_doc
    assert "لا تنشئان نموذجًا أو Vosk" in module_doc
