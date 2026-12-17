# -*- coding: utf-8 -*-
"""اختبارات مخطط استخراج الصوت — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "study" / "audio_extraction_planner.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("audio_extraction_planner", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_extension_allowlist(mod):
    for name in ("lecture.mp3", "book.wav", "voice.M4A", "tone.flac"):
        mod.plan_extraction(name, 100)
    for bad in ("video.mp4", "script.py", "archive.zip", "no_ext"):
        with pytest.raises(mod.PlanError):
            mod.plan_extraction(bad, 100)


def test_unsafe_names_rejected(mod):
    for bad in ("a<b.mp3", "pipe|.mp3", "back..mp3", "  .mp3"):
        with pytest.raises(mod.PlanError):
            mod.plan_extraction(bad, 100)


def test_duration_and_channels_validation(mod):
    with pytest.raises(mod.PlanError):
        mod.plan_extraction("a.mp3", 0)
    with pytest.raises(mod.PlanError):
        mod.plan_extraction("a.mp3", -5)
    with pytest.raises(mod.PlanError):
        mod.plan_extraction("a.mp3", 100, channels="5.1")
    with pytest.raises(mod.PlanError):
        mod.plan_extraction("a.mp3", 100, sample_rate=12345)


def test_sample_rates_allowlist(mod):
    for rate in mod.ALLOWED_SAMPLE_RATES:
        mod.plan_extraction("a.mp3", 100, sample_rate=rate)


def test_segment_short_file_single_segment(mod):
    segments = mod.segment_plan(120, part_seconds=600, overlap_seconds=5)
    assert segments == ((0.0, 120.0),)


def test_segment_split_with_overlap(mod):
    segments = mod.segment_plan(1500, part_seconds=600, overlap_seconds=5)
    assert len(segments) == 3
    starts = [s for s, _ in segments]
    ends = [e for _, e in segments]
    assert starts == [0.0, 595.0, 1190.0]
    assert ends[-1] == 1500.0
    for (s1, e1), (s2, e2) in zip(segments, segments[1:]):
        assert s2 < e1  # تراكب فعلًا
        assert e1 <= s2 + 600


def test_segment_validation(mod):
    with pytest.raises(mod.PlanError):
        mod.segment_plan(100, part_seconds=5)
    with pytest.raises(mod.PlanError):
        mod.segment_plan(100, part_seconds=100, overlap_seconds=60)
    with pytest.raises(mod.PlanError):
        mod.segment_plan(-1)


def test_exact_fit_no_tiny_tail(mod):
    segments = mod.segment_plan(1200, part_seconds=600, overlap_seconds=0)
    assert segments == ((0.0, 600.0), (600.0, 1200.0))


def test_file_names_deterministic_and_sorted(mod):
    plan = mod.plan_extraction("مادة/درس.mp3", 1500, part_seconds=600, overlap_seconds=5)
    names = mod.plan_file_names(plan)
    assert names == sorted(names)
    assert len(names) == len(plan.segments)
    assert names[0].endswith("_part1.mp3") and "_part3.mp3" in names[-1]


def test_width_grows_with_many_parts(mod):
    plan = mod.plan_extraction("a.mp3", 3600 * 3, part_seconds=600, overlap_seconds=0)
    names = mod.plan_file_names(plan)
    assert "_part10." in names[9]
