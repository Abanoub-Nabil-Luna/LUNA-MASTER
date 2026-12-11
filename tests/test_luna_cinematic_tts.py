# -*- coding: utf-8 -*-
"""اختبارات LOKY-122 — الإخراج الصوتي السينمائي (بدون Piper ولا صوت حقيقي)."""
from __future__ import annotations

import sys
import wave
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
VOICE = REPO / "modules" / "voice"
for p in (str(REPO), str(VOICE)):
    if p not in sys.path:
        sys.path.insert(0, p)

import luna_cinematic_tts as tts  # noqa: E402


def make_fake_wav(path: str, seconds: float = 0.5, rate: int = 22050) -> None:
    with wave.open(path, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(b"\x00\x00" * int(rate * seconds))


def test_feature_identity():
    assert tts.FEATURE_ID == "LOKY-122"
    assert tts.FEATURE_NAME == "الإخراج الصوتي السينمائي"
    assert "LOKY-122" in (tts.__doc__ or "")


def test_split_segments_arabic_and_english():
    segments = tts.split_segments("جملة أولى هنا. جملة ثانية! سؤال؟ and one more?")
    assert segments == ["جملة أولى هنا.", "جملة ثانية!", "سؤال؟", "and one more?"]
    assert tts.split_segments("") == []
    assert tts.split_segments("   ") == []


def test_plan_narration_styles_and_timing():
    plan = tts.plan_narration("جملة قصيرة. وجملة أخرى أطول قليلًا!", "dramatic")
    assert plan["state"] == "ok"
    assert plan["segment_count"] == 2
    assert plan["style_settings"]["pause_ms"] == tts.STYLES["dramatic"]["pause_ms"]
    first, second = plan["segments"]
    assert first["pause_after_ms"] == plan["style_settings"]["pause_ms"]
    assert second["pause_after_ms"] == 0
    assert second["start_ms"] == first["start_ms"] + first["duration_ms"] + first["pause_after_ms"]
    assert plan["total_ms"] == second["start_ms"] + second["duration_ms"]


def test_plan_rejects_unknown_style_and_empty_text():
    out = tts.plan_narration("نص", "cinematic-ultra")
    assert out["state"] == "error_unknown_style"
    out2 = tts.plan_narration("  ", "formal")
    assert out2["state"] == tts.STATE_EMPTY


def test_longer_texts_take_more_time():
    short = tts.plan_narration("كلمة.", "formal")
    long = tts.plan_narration("كلمة كلمة كلمة كلمة كلمة كلمة.", "formal")
    assert long["segments"][0]["duration_ms"] > short["segments"][0]["duration_ms"]


def test_synth_without_deps_or_voice_returns_setup():
    plan = tts.plan_narration("نص تجريبي.", "formal")
    out = tts.synth_segments(lambda: None, "missing.onnx", plan, "/tmp/luna-tts-test")
    assert out["state"] == tts.STATE_NEEDS_SETUP
    assert out["setup_guide"] == tts.SETUP_GUIDE

    def raising():
        raise ImportError("piper missing")
    out2 = tts.synth_segments(raising, "missing.onnx", plan, "/tmp/luna-tts-test")
    assert out2["state"] == tts.STATE_NEEDS_SETUP


def test_synth_with_injected_fake_produces_files(tmp_path):
    voice_file = tmp_path / "voice.onnx"
    voice_file.touch()
    plan = tts.plan_narration("الأولى هنا. والثانية هناك!", "warm")

    calls = []

    def fake_synth(text, voice, out_path, length_scale=1.0):
        calls.append({"text": text, "length_scale": length_scale})
        make_fake_wav(out_path, seconds=0.3)

    out = tts.synth_segments(lambda: fake_synth, str(voice_file), plan, tmp_path / "out")
    assert out["state"] == "ok"
    assert out["total_segments"] == 2
    assert [c["text"] for c in calls] == ["الأولى هنا.", "والثانية هناك!"]
    assert calls[0]["length_scale"] == tts.STYLES["warm"]["length_scale"]
    for produced in out["files"]:
        assert Path(produced["path"]).is_file()


def test_synth_with_empty_plan_is_honest():
    out = tts.synth_segments(lambda: object(), "v.onnx", {"segments": []}, "/tmp/x")
    assert out["state"] == tts.STATE_EMPTY


def test_wav_duration_measurement(tmp_path):
    target = tmp_path / "sample.wav"
    make_fake_wav(str(target), seconds=1.0, rate=22050)
    duration = tts.wav_duration_ms(target)
    assert 950 <= duration <= 1050
