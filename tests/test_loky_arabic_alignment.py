# -*- coding: utf-8 -*-
"""Tests for the optional offline Arabic WhisperX character-alignment path."""
from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

import loky_speech as speech  # noqa: E402


@pytest.fixture(autouse=True)
def reset_alignment_cache(monkeypatch):
    speech._ARABIC_ALIGN_MODEL = None
    speech._ARABIC_ALIGN_METADATA = None
    speech._ARABIC_ALIGN_FUNCTION = None
    monkeypatch.setenv("LOKY_WHISPERX_KEEP_MODEL", "0")
    yield
    speech._ARABIC_ALIGN_MODEL = None
    speech._ARABIC_ALIGN_METADATA = None
    speech._ARABIC_ALIGN_FUNCTION = None


def test_arabic_graphemes_map_to_existing_oculus_viseme_channels():
    expected = {
        "ب": "PP",
        "م": "PP",
        "ف": "FF",
        "ث": "TH",
        "ت": "DD",
        "ك": "KK",
        "ق": "KK",
        "س": "SS",
        "ن": "NN",
        "ر": "RR",
        "ا": "AA",
        "ي": "I",
        "و": "U",
    }
    assert {char: speech.arabic_character_viseme(char) for char in expected} == expected
    assert speech.arabic_character_viseme(" ") is None
    assert speech.arabic_character_viseme("ـ") is None
    assert speech.arabic_character_viseme("\\t") is None
    assert speech.arabic_character_viseme("ل") == "DD"
    assert speech.arabic_character_viseme("؟") is None


def test_character_timestamps_are_sorted_merged_and_converted_to_milliseconds():
    timeline = speech.build_arabic_character_viseme_timeline([
        {"char": "ا", "start": 0.30, "end": 0.40},
        {"char": "ب", "start": 0.10, "end": 0.20},
        {"char": "م", "start": 0.21, "end": 0.27},
        {"char": "ف", "start": 0.55, "end": 0.67},
        {"char": "؟", "start": 0.70, "end": 0.80},
        {"char": "ن", "start": float("nan"), "end": 0.90},
        {"char": "ر", "start": 0.90, "end": 0.80},
        None,
    ])

    assert timeline == [
        {"start_ms": 100.0, "end_ms": 270.0, "viseme": "PP"},
        {"start_ms": 300.0, "end_ms": 400.0, "viseme": "AA"},
        {"start_ms": 550.0, "end_ms": 670.0, "viseme": "FF"},
    ]
    assert timeline == sorted(timeline, key=lambda row: row["start_ms"])


def _install_fake_whisperx(monkeypatch, *, punkt_available=True):
    import numpy as np

    loaded = {"model_calls": [], "align_calls": []}
    nltk = types.ModuleType("nltk")

    class _Data:
        @staticmethod
        def find(resource):
            if not punkt_available:
                raise LookupError(resource)
            return resource

    nltk.data = _Data()

    alignment = types.ModuleType("whisperx.alignment")

    def load_align_model(language_code, device, model_dir=None, model_cache_only=False):
        loaded["model_calls"].append({
            "language_code": language_code,
            "device": device,
            "model_dir": model_dir,
            "model_cache_only": model_cache_only,
        })
        return object(), {"language": "ar"}

    def align(segments, model, metadata, audio, device, **kwargs):
        loaded["align_calls"].append({
            "segments": segments,
            "device": device,
            "kwargs": kwargs,
        })
        return {
            "segments": [{
                "chars": [
                    {"char": "ب", "start": 0.1, "end": 0.2},
                    {"char": "ا", "start": 0.21, "end": 0.3},
                ]
            }]
        }

    alignment.load_align_model = load_align_model
    alignment.align = align

    audio_module = types.ModuleType("whisperx.audio")
    audio_module.load_audio = lambda _path: np.zeros(16000, dtype="float32")

    whisperx = types.ModuleType("whisperx")
    whisperx.__path__ = []
    monkeypatch.setitem(sys.modules, "nltk", nltk)
    monkeypatch.setitem(sys.modules, "whisperx", whisperx)
    monkeypatch.setitem(sys.modules, "whisperx.alignment", alignment)
    monkeypatch.setitem(sys.modules, "whisperx.audio", audio_module)
    return loaded


def test_alignment_uses_cached_arabic_model_on_cpu_and_returns_character_timing(tmp_path, monkeypatch):
    loaded = _install_fake_whisperx(monkeypatch)
    audio_file = tmp_path / "voice.mp3"
    audio_file.write_bytes(b"x" * 2048)

    timeline = speech.align_arabic_tts_file(str(audio_file), "باب")

    assert timeline == [
        {"start_ms": 100.0, "end_ms": 200.0, "viseme": "PP"},
        {"start_ms": 210.0, "end_ms": 300.0, "viseme": "AA"},
    ]
    assert loaded["model_calls"] == [{
        "language_code": "ar",
        "device": "cpu",
        "model_dir": None,
        "model_cache_only": True,
    }]
    assert loaded["align_calls"][0]["device"] == "cpu"
    assert loaded["align_calls"][0]["kwargs"]["return_char_alignments"] is True
    # The large model is released again on the low-memory default path.
    assert speech._ARABIC_ALIGN_MODEL is None


def test_alignment_fails_closed_when_local_punkt_data_is_missing(tmp_path, monkeypatch):
    loaded = _install_fake_whisperx(monkeypatch, punkt_available=False)
    audio_file = tmp_path / "voice.mp3"
    audio_file.write_bytes(b"x" * 2048)

    with pytest.raises(RuntimeError, match="Punkt"):
        speech.align_arabic_tts_file(str(audio_file), "أهلاً")

    # No model load is attempted, and no NLTK download API is called.
    assert loaded["model_calls"] == []


def test_alignment_rejects_long_audio_before_loading_models(tmp_path, monkeypatch):
    loaded = _install_fake_whisperx(monkeypatch)
    audio_file = tmp_path / "voice.mp3"
    audio_file.write_bytes(b"x" * 2048)

    import numpy as np
    audio_module = sys.modules["whisperx.audio"]
    audio_module.load_audio = lambda _path: np.zeros(46 * speech.SAMPLE_RATE, dtype="float32")

    with pytest.raises(ValueError, match="أطول"):
        speech.align_arabic_tts_file(str(audio_file), "جملة", max_audio_seconds=45)

    assert loaded["model_calls"] == []


def test_main_keeps_arabic_alignment_optional_and_preserves_word_boundary_fallback():
    import sys
    sys.path.insert(0, str(ROOT / 'tests'))
    from main_source import main_source
    source = main_source()
    WORKERS_SRC = (Path(__file__).resolve().parents[1] / 'modules' / 'workers' / 'background.py').read_text(encoding='utf-8')
    assert "arabic_tts_alignment_enabled" in source
    assert "settings_arabic_align_toggle" in source
    assert "align_arabic_tts_file(audio_path, transcript)" in WORKERS_SRC
    assert "self._emit_optional_arabic_alignment(path, clean_text)" in WORKERS_SRC
    assert "tts.viseme_ready.connect" in source
    assert "build_approximate_viseme_timeline(current_tts_text, duration_ms)" in source
    assert "LOKY_WHISPERX_ALIGN_MODEL_DIR" in source


def test_arabic_harakat_split_grapheme_timing_into_consonant_and_vowel_visemes():
    timeline = speech.build_arabic_character_viseme_timeline([
        {"char": "بَ", "start": 0.00, "end": 0.10},
        {"char": "مِ", "start": 0.20, "end": 0.30},
        {"char": "تُ", "start": 0.40, "end": 0.50},
        {"char": "نْ", "start": 0.60, "end": 0.70},
    ])

    assert timeline == [
        {"start_ms": 0.0, "end_ms": 66.0, "viseme": "PP"},
        {"start_ms": 66.0, "end_ms": 100.0, "viseme": "AA"},
        {"start_ms": 200.0, "end_ms": 266.0, "viseme": "PP"},
        {"start_ms": 266.0, "end_ms": 300.0, "viseme": "I"},
        {"start_ms": 400.0, "end_ms": 466.0, "viseme": "DD"},
        {"start_ms": 466.0, "end_ms": 500.0, "viseme": "U"},
        {"start_ms": 600.0, "end_ms": 700.0, "viseme": "NN"},
    ]


def test_arabic_diacritic_only_segments_map_to_vowels_and_shadda_stays_silent():
    assert speech.arabic_character_viseme("\u064e") == "AA"
    assert speech.arabic_character_viseme("\u0650") == "I"
    assert speech.arabic_character_viseme("\u064f") == "U"
    assert speech.arabic_character_viseme("\u0652") is None
    assert speech.arabic_character_viseme("\u0651") is None
    assert speech.arabic_character_viseme("ب\u0651َ") == "PP"


def test_word_initial_article_sun_letter_drops_the_lam_event():
    timeline = speech.build_arabic_character_viseme_timeline([
        {"char": "ا", "start": 0.00, "end": 0.08},
        {"char": "ل", "start": 0.08, "end": 0.14},
        {"char": "ش", "start": 0.14, "end": 0.24},
        {"char": "م", "start": 0.24, "end": 0.32},
        {"char": "س", "start": 0.32, "end": 0.42},
    ])
    visemes = [event["viseme"] for event in timeline]
    assert "AA" in visemes
    assert "DD" not in visemes
    assert "SS" in visemes


def test_article_after_prefix_keeps_the_lam_event_in_character_path():
    timeline = speech.build_arabic_character_viseme_timeline([
        {"char": "ب", "start": 0.00, "end": 0.08},
        {"char": "ا", "start": 0.08, "end": 0.14},
        {"char": "ل", "start": 0.14, "end": 0.20},
        {"char": "س", "start": 0.20, "end": 0.30},
    ])
    visemes = [event["viseme"] for event in timeline]
    assert "DD" in visemes


def test_cross_word_alef_then_lam_is_not_assimilated():
    timeline = speech.build_arabic_character_viseme_timeline([
        {"char": "ق", "start": 0.00, "end": 0.08},
        {"char": "ر", "start": 0.08, "end": 0.16},
        {"char": "أ", "start": 0.16, "end": 0.24},
        {"char": " ", "start": 0.24, "end": 0.28},
        {"char": "ل", "start": 0.28, "end": 0.34},
        {"char": "و", "start": 0.34, "end": 0.42},
        {"char": "ن", "start": 0.42, "end": 0.50},
        {"char": "ا", "start": 0.50, "end": 0.60},
    ])
    visemes = [event["viseme"] for event in timeline]
    assert "DD" in visemes
