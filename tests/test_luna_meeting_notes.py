# -*- coding: utf-8 -*-
"""اختبارات CAP-meeting_notes — محاضر الاجتماعات (بدون whisper/pyannote حقيقيين)."""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
VOICE = REPO / "modules" / "voice"
for p in (str(REPO), str(VOICE)):
    if p not in sys.path:
        sys.path.insert(0, p)

import luna_meeting_notes as mnotes  # noqa: E402

RAW_TURNS = [
    {"start": 0.0, "end": 4.0, "speaker": "S0", "text": "صباح الخير"},
    {"start": 4.5, "end": 9.0, "speaker": "S0", "text": "اتفقنا على موعد الإطلاق"},
    {"start": 9.2, "end": 15.0, "speaker": "S1", "text": "سأقوم بتحديث التقرير غدًا"},
    {"start": 15.5, "end": 21.0, "speaker": "S1", "text": "وأنتم راجعوا العقد قبل الجمعة"},
    {"start": 21.2, "end": 26.0, "speaker": "S2", "text": "لازم نجهّز العرض التقديمي"},
]


def test_feature_identity():
    assert mnotes.FEATURE_ID == "CAP-meeting_notes"
    assert mnotes.FEATURE_NAME == "ملاحظات الاجتماعات بموافقة المشاركين"
    assert "CAP-meeting_notes" in (mnotes.__doc__ or "")


def test_consent_gate_is_absolute():
    out = mnotes.run_meeting_notes(
        lambda: object(), lambda: object(), "meeting.wav", consent=False)
    assert out["state"] == mnotes.STATE_CONSENT_REQUIRED
    assert "موافقة" in out["reason_ar"]


def test_without_deps_returns_setup_even_with_consent():
    def raising():
        raise ImportError("faster-whisper missing")
    out = mnotes.run_meeting_notes(raising, lambda: None, "meeting.wav", consent=True)
    assert out["state"] == mnotes.STATE_NEEDS_SETUP
    assert out["setup_guide"] == mnotes.SETUP_GUIDE
    out2 = mnotes.run_meeting_notes(lambda: None, lambda: None, "meeting.wav", consent=True)
    assert out2["state"] == mnotes.STATE_NEEDS_SETUP


def test_turn_merging_same_speaker_and_ordering():
    merged = mnotes.turn_items_to_transcript(list(reversed(RAW_TURNS)))
    assert len(merged) == 3
    assert merged[0]["speaker"] == "S0"
    assert "صباح الخير" in merged[0]["text"]
    assert merged[1]["end"] == 21.0
    merged_with_empty = mnotes.turn_items_to_transcript(
        RAW_TURNS + [{"start": 26.0, "end": 27.0, "speaker": "S2", "text": "  "}])
    assert len(merged_with_empty) == 3


def test_action_and_decision_extraction():
    notes = mnotes.build_meeting_notes(RAW_TURNS)
    assert notes["state"] == mnotes.STATE_OK
    action_texts = " ".join(a["text"] for a in notes["action_items"])
    assert "سأقوم" in action_texts and "راجعوا" in action_texts
    decision_texts = " ".join(d["text"] for d in notes["decisions"])
    assert "اتفقنا" in decision_texts


def test_speaker_stats_share_sums_near_100():
    notes = mnotes.build_meeting_notes(RAW_TURNS)
    total_share = sum(row["share_pct"] for row in notes["stats"])
    assert 99.0 <= total_share <= 101.0
    assert notes["participants"] == ["S1", "S0", "S2"]


def test_empty_transcript_is_honest():
    out = mnotes.build_meeting_notes([])
    assert out["state"] == "error_no_transcript"


def test_full_pipeline_with_injected_fake_stt_and_diarizer():
    segments = [
        {"start": 0.0, "end": 5.0, "text": "اتفقنا على الخطة"},
        {"start": 5.5, "end": 11.0, "text": "سأقوم بالمهمة"},
    ]
    speakers = [{"speaker": "S0"}, {"speaker": "S1"}]
    out = mnotes.run_meeting_notes(
        lambda: lambda path: segments,
        lambda: lambda path: speakers,
        "meeting.wav",
        consent=True,
    )
    assert out["state"] == mnotes.STATE_OK
    assert out["feature_id"] == "CAP-meeting_notes"
    assert len(out["timeline"]) == 2
    assert len(out["action_items"]) == 1
    assert len(out["decisions"]) == 1


def test_object_style_segments_supported():
    class Seg:
        def __init__(self, start, end, text):
            self.start, self.end, self.text = start, end, text

    out = mnotes.run_meeting_notes(
        lambda: lambda path: [Seg(0.0, 3.0, "سنقوم بالمراجعة")],
        lambda: lambda path: ["S0"],
        "meeting.wav",
        consent=True,
    )
    assert out["state"] == mnotes.STATE_OK
    assert out["action_items"][0]["text"] == "سنقوم بالمراجعة"
