# -*- coding: utf-8 -*-
"""إثبات المسار التشغيلي TTS → Viseme → حركة الفم (المرحلة 5 من تدقيق VEIO).

يفحص السلسلة كاملة بلا جهاز على ثلاثة مستويات:
1. المنتِجون الثلاثة (Edge-TTS WordBoundary، محاذاة WhisperX، البديل التقريبي)
   ينتجون خطوطًا زمنية مطابقة لعقد المستهلك.
2. محرك السلوك يقبل كل تسمية تنتجها المسارات فعليًا في set_viseme.
3. الأسلاك الفعلية بين TTSWorker وvoice_runtime وmain موجودة على المصدر.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))
sys.path.insert(0, str(ROOT / "modules" / "core" / "ui_support"))

import loky_speech as speech  # noqa: E402
import lipsync_chain_verification as chain  # noqa: E402
from luna_avatar_behavior import (  # noqa: E402
    LunaAvatarBehaviorEngine,
    build_approximate_viseme_timeline,
    build_viseme_timeline,
)


# ---------------------------------------------------------------- منتجو التوقيت

EDGE_TTS_BOUNDARIES = [
    {"offset": 0, "duration": 3_000_000, "text": "أهلاً"},  # 300ms
    {"offset": 3_100_000, "duration": 5_000_000, "text": "بك"},  # 310ms + 500ms
    {"offset": 8_200_000, "duration": 12_000_000, "text": "كيف حالك؟"},  # 820ms + 1200ms
]

WHISPERX_CHAR_SEGMENTS = [
    {"char": "أ", "start": 0.00, "end": 0.06},
    {"char": "ه", "start": 0.06, "end": 0.12},
    {"char": "ل", "start": 0.12, "end": 0.18},
    {"char": "اً", "start": 0.18, "end": 0.26},
    {"char": "ب", "start": 0.30, "end": 0.36},
    {"char": "ك", "start": 0.36, "end": 0.42},
]

APPROX_TEXT = "أهلاً بك. كيف حالك اليوم؟"
APPROX_DURATION_MS = 3200.0


def _produced_labels(timeline):
    return {event["viseme"] for event in timeline}


def test_edge_tts_word_boundary_timeline_conforms_to_consumer_contract():
    timeline = build_viseme_timeline(EDGE_TTS_BOUNDARIES)
    assert timeline, "مسار Edge-TTS لم ينتج أي حدث."

    report = chain.verify_viseme_timeline(timeline, audio_duration_ms=2200.0)
    assert report["errors"] == []
    assert report["ok"] is True
    assert report["stats"]["events"] == len(timeline)
    assert all("start_ms" in event and "end_ms" in event and "viseme" in event for event in timeline)
    assert timeline == sorted(timeline, key=lambda event: (event["start_ms"], event["end_ms"]))


def test_whisperx_character_timeline_conforms_to_consumer_contract():
    timeline = speech.build_arabic_character_viseme_timeline(WHISPERX_CHAR_SEGMENTS)
    assert timeline, "مسار WhisperX لم ينتج أي حدث."

    report = chain.verify_viseme_timeline(timeline)
    assert report["errors"] == []
    assert report["ok"] is True
    # الفتحة على الألف تُنتج قناة AA الصريحة داخل خط WhisperX.
    assert any(event["viseme"] == "AA" for event in timeline)


def test_approximate_fallback_timeline_covers_duration_and_conforms():
    timeline = build_approximate_viseme_timeline(APPROX_TEXT, APPROX_DURATION_MS)
    assert timeline, "المسار التقريبي لم ينتج أي حدث."

    report = chain.verify_viseme_timeline(timeline, audio_duration_ms=APPROX_DURATION_MS)
    assert report["errors"] == []
    assert report["ok"] is True
    stats = report["stats"]
    assert stats["start_ms"] >= 0.0
    assert stats["end_ms"] <= APPROX_DURATION_MS + chain.DURATION_TOLERANCE_DEFAULT_MS


def test_verify_chain_results_covers_all_three_producers():
    results = {
        "edge_tts": build_viseme_timeline(EDGE_TTS_BOUNDARIES),
        "whisperx": speech.build_arabic_character_viseme_timeline(WHISPERX_CHAR_SEGMENTS),
        "approximate": build_approximate_viseme_timeline(APPROX_TEXT, APPROX_DURATION_MS),
    }
    report = chain.verify_chain_results(results)
    assert report["ok"] is True
    assert set(report["producers"]) == {"edge_tts", "whisperx", "approximate"}
    assert report["labels_accepted"] is True
    assert report["labels"], "لم تُجمع أي تسمية من المسارات."


# ------------------------------------------------------- المستهلك (المحرك والاختيار)

def test_engine_accepts_every_produced_viseme_label():
    produced = set()
    produced |= _produced_labels(build_viseme_timeline(EDGE_TTS_BOUNDARIES))
    produced |= _produced_labels(speech.build_arabic_character_viseme_timeline(WHISPERX_CHAR_SEGMENTS))
    produced |= _produced_labels(build_approximate_viseme_timeline(APPROX_TEXT, APPROX_DURATION_MS))

    engine = LunaAvatarBehaviorEngine(seed=7)
    for label in sorted(produced):
        engine.set_viseme(label, 0.6)
        if chain.normalize_viseme_label(label) == chain.SILENCE_LABEL:
            assert not engine._viseme and not engine._oculus_viseme, label
        else:
            assert engine._viseme or engine._oculus_viseme, f"المحرك تجاهل التسمية {label!r}"


def test_engine_frame_carries_produced_viseme():
    engine = LunaAvatarBehaviorEngine(seed=3)
    engine.set_state("speaking")
    engine.set_viseme("AA", 0.8)
    frame = engine.step(1 / 60)
    assert frame.oculus_visemes.get("AA", 0.0) > 0.0
    assert frame.arkit_blendshapes.get("viseme_AA", 0.0) > 0.0

    engine.set_viseme("aa", 0.8)
    frame = engine.step(1 / 60)
    assert frame.vrm_expressions.get("aa", 0.0) > 0.0


def test_sampling_mirror_returns_events_across_the_whole_timeline():
    timeline = build_viseme_timeline(EDGE_TTS_BOUNDARIES)
    stats = chain.verify_viseme_timeline(timeline)["stats"]
    start, end = stats["start_ms"], stats["end_ms"]

    sampled = [
        chain.select_viseme_event(timeline, position)
        for position in [start + (end - start) * ratio / 40 for ratio in range(41)]
    ]
    # معظم المواضع داخل النطاق تُنتج حدثًا (فجوات الكلام بين الكلمات استثناء مشروع).
    hits = [event for event in sampled if event is not None]
    assert len(hits) >= len(sampled) // 2
    for event in hits:
        assert chain.viseme_weight_at(event, event["start_ms"] + 1.0) >= 0.0


def test_consumer_source_contract_matches_mirror_math():
    source = (ROOT / "modules" / "services" / "voice_runtime.py").read_text(encoding="utf-8")
    # قاعدة أول تطابق نفسها في المستهلك.
    assert "if start_ms <= position < end_ms:" in source
    # مظروف الحواف بنفس المعاملات التي تعكسها النسخة المطابقة.
    assert "progress / 0.18" in source
    assert "0.78 * edge" in source
    # الوجهة النهائية لكل حدث: set_viseme على محرك السلوك.
    assert "ev_avatar.set_viseme(event.get('viseme'), weight)" in source


# --------------------------------------------------- الأسلاك الفعلية للمسار التشغيلي

def test_wiring_source_contract_ttsworker_to_avatar():
    sys.path.insert(0, str(ROOT / "tests"))
    from main_source import main_source

    source = main_source()
    # 1) ملف الصوت الجاهز يحمل الخط الزمني الأولي (WordBoundary) إلى التشغيل.
    assert "tts.file_ready.connect(" in source
    assert "play_audio(path, t.viseme_timeline, t.text, t.prosody_timeline)" in source
    # 2) المحاذاة العربية المتأخرة تستبدل الخط الزمني أثناء تشغيل نفس الملف.
    assert "tts.viseme_ready.connect(" in source
    assert "_apply_async_tts_viseme_alignment" in source
    assert "def _apply_async_tts_viseme_alignment(worker, timeline):" in source
    assert "current_path == worker_path" in source
    # 3) التشغيل الفعلي: الموضع الحالي يقود حركة الفم، والمدة تبني البديل التقريبي.
    assert "player.positionChanged.connect(_update_luna_lipsync)" in source
    assert "player.durationChanged.connect(_on_audio_duration_changed)" in source


def test_alignment_is_optional_gated_and_fails_open_to_existing_timeline():
    workers = (ROOT / "modules" / "workers" / "background.py").read_text(encoding="utf-8")
    # البوابة: المحاذاة الاختيارية معطّلة افتراضيًا ولا تُشغَّل إلا من الإعدادات.
    assert "PARTIAL_FEATURES.state.get('arabic_tts_alignment_enabled', False)" in workers
    # فشل المحاذاة لا يكسر الصوت: يُسجَّل ويبقى خط WordBoundary موجودًا.
    assert "LOK.audit('arabic_tts_alignment_fallback'" in workers
    # المحاذاة تُستدعى بعد file_ready وليس قبلها (الصوت لا ينتظر WhisperX).
    assert workers.index("self.file_ready.emit(path)") < workers.index("self._emit_optional_arabic_alignment(path, clean_text)")


# ------------------------------------------------------------ رفض المدخلات التالفة

def test_verification_rejects_malformed_timelines():
    assert chain.verify_viseme_timeline("not a list")["ok"] is False

    report = chain.verify_viseme_timeline([
        {"start_ms": 100.0, "end_ms": 80.0, "viseme": "AA"},      # نهاية قبل البداية
        {"start_ms": float("nan"), "end_ms": 200.0, "viseme": "PP"},  # NaN
        {"start_ms": 210.0, "end_ms": 260.0, "viseme": "XX"},     # تسمية غير معروفة
        {"start_ms": 270.0, "end_ms": 300.0},                      # بلا تسمية
    ])
    assert report["ok"] is False
    assert len(report["errors"]) == 4


def test_verification_warns_on_out_of_order_and_overrun():
    report = chain.verify_viseme_timeline(
        [
            {"start_ms": 500.0, "end_ms": 600.0, "viseme": "AA"},
            {"start_ms": 100.0, "end_ms": 200.0, "viseme": "PP"},
        ],
        audio_duration_ms=300.0,
    )
    assert report["ok"] is True  # تحذيرات لا تكسر العقد
    assert any("غير مرتّب" in warning for warning in report["warnings"])
    assert any("تتجاوز مدة الصوت" in warning for warning in report["warnings"])


def test_silence_label_is_part_of_the_contract():
    assert chain.label_is_accepted("SIL")
    engine = LunaAvatarBehaviorEngine(seed=11)
    engine.set_viseme("AA", 0.6)
    engine.set_viseme("SIL", 0.6)
    assert not engine._viseme and not engine._oculus_viseme
