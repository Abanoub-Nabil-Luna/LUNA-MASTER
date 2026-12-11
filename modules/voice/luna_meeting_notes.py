# -*- coding: utf-8 -*-
"""Capability: CAP-meeting_notes (ملاحظات الاجتماعات بموافقة المشاركين).

تحويل تسجيل اجتماع إلى محضر منظّم: متحدّثون، خط زمني، نقاط قرارات، وبنود عمل.
الاعتماديات المقترحة faster-whisper (MIT) للنسخ و pyannote-audio (MIT) لتمييز
المتحدثين — اختيارية مع تحميل مؤجّل. المنطق التحضيري (بوابة الموافقة، دمج
الأسطر في أدوار متحدثين، استخراج بنود العمل) Python خالص مُختبَر عبر حقن
منسّخ ومُميّز وهميين.

قاعدة الصدق في هذا المحرك:
- لا تسجيل ولا نسخ إلا بموافقة صريحة لكل اجتماع (consent=True) — الرفض حالة
  واضحة، لا التفاف.
- بدون الحزم الاختيارية: حالة unavailable_needs_setup — لا محضر وهمي.
- الصوت والنص تبقى على الجهاز؛ لا يخرج أي مقطع من الجهاز.
"""
from __future__ import annotations

import re

FEATURE_ID = "CAP-meeting_notes"
FEATURE_NAME = "ملاحظات الاجتماعات بموافقة المشاركين"

SETUP_GUIDE = [
    "1) python -m pip install faster-whisper pyannote-audio (قسم الصوت في requirements-optional.txt).",
    "2) اقبل نماذج pyannote مرة واحدة من HuggingFace على جهازك.",
    "3) احصل على موافقة صريحة من كل المشاركين قبل أي تسجيل — البوابة ترفض بدونها.",
]

STATE_CONSENT_REQUIRED = "error_consent_required"
STATE_NEEDS_SETUP = "unavailable_needs_setup"
STATE_OK = "ok"

ACTION_PATTERN = re.compile(
    r"(?:يجب|لازم|مطلوب|سوف|سأقوم|سنقوم|مهمة|تابع|راجع|سلم|جهّز|جهز"
    r"|\b(?:todo|action item|follow ?up|will do|need to|must)\b)",
    re.I,
)
DECISION_PATTERN = re.compile(
    r"(?:اتفقنا|قرار|قررنا|موافقة|تمت الموافقة|\b(?:decided|agreed|approved)\b)",
    re.I,
)


def turn_items_to_transcript(items: list[dict]) -> list[dict]:
    """دمج كلمات/أسطر المُميّز إلى أدوار متحدث متتالية (مُدخل: start، end، speaker، text)."""
    merged = []
    for item in sorted(items, key=lambda x: (float(x.get("start", 0.0)), )):
        speaker = str(item.get("speaker", "S0"))
        text = str(item.get("text", "")).strip()
        if not text:
            continue
        if merged and merged[-1]["speaker"] == speaker:
            last = merged[-1]
            last["text"] = f"{last['text']} {text}".strip()
            last["end"] = float(item.get("end", last["end"]))
        else:
            merged.append({
                "speaker": speaker,
                "start": round(float(item.get("start", 0.0)), 2),
                "end": round(float(item.get("end", 0.0)), 2),
                "text": text,
            })
    return merged


def extract_action_items(turns: list[dict]) -> list[dict]:
    actions = []
    for turn in turns:
        if ACTION_PATTERN.search(turn["text"]):
            actions.append({
                "speaker": turn["speaker"],
                "start": turn["start"],
                "text": turn["text"],
            })
    return actions


def extract_decisions(turns: list[dict]) -> list[dict]:
    decisions = []
    for turn in turns:
        if DECISION_PATTERN.search(turn["text"]):
            decisions.append({"speaker": turn["speaker"], "start": turn["start"], "text": turn["text"]})
    return decisions


def speaker_stats(turns: list[dict]) -> list[dict]:
    totals: dict[str, float] = {}
    counts: dict[str, int] = {}
    for turn in turns:
        span = max(0.0, float(turn["end"]) - float(turn["start"]))
        totals[turn["speaker"]] = totals.get(turn["speaker"], 0.0) + span
        counts[turn["speaker"]] = counts.get(turn["speaker"], 0) + 1
    overall = sum(totals.values()) or 1.0
    return [
        {
            "speaker": speaker,
            "turns": counts[speaker],
            "seconds": round(totals[speaker], 1),
            "share_pct": round(totals[speaker] * 100.0 / overall, 1),
        }
        for speaker in sorted(totals, key=lambda s: -totals[s])
    ]


def build_meeting_notes(transcript_turns: list[dict]) -> dict:
    turns = turn_items_to_transcript(transcript_turns)
    if not turns:
        return {"state": "error_no_transcript", "reason_ar": "لا يوجد نص نسخ لتحويله إلى محضر."}
    actions = extract_action_items(turns)
    decisions = extract_decisions(turns)
    return {
        "state": STATE_OK,
        "participants": [row["speaker"] for row in speaker_stats(turns)],
        "timeline": turns,
        "action_items": actions,
        "decisions": decisions,
        "stats": speaker_stats(turns),
        "summary_ar": (
            f"{len(turns)} مقطعًا، {len(actions)} بند عمل، {len(decisions)} قرارًا، "
            f"و{len(turns and [1] or [])} اجتماع بمشاركين {len(set(t['speaker'] for t in turns))}."
        ),
    }


def run_meeting_notes(transcriber_loader, diarizer_loader, audio_path: str, consent: bool) -> dict:
    if not consent:
        return {
            "state": STATE_CONSENT_REQUIRED,
            "reason_ar": "لا تسجيل ولا نسخ بدون موافقة صريحة من كل المشاركين.",
        }
    try:
        transcriber = transcriber_loader()
        diarizer = diarizer_loader()
    except Exception as exc:
        return {
            "state": STATE_NEEDS_SETUP,
            "setup_guide": SETUP_GUIDE,
            "reason_ar": f"تعذّر تحميل مكوّنات النسخ: {exc}",
        }
    if transcriber is None or diarizer is None:
        return {
            "state": STATE_NEEDS_SETUP,
            "setup_guide": SETUP_GUIDE,
            "reason_ar": "faster-whisper أو pyannote غير مثبّتَين — التثبيت اختياري والمعالجة محلية.",
        }
    raw = []
    segments = transcriber(str(audio_path))
    speakers = diarizer(str(audio_path))
    for index, segment in enumerate(segments):
        if isinstance(segment, dict):
            start, end, text = segment.get("start", 0.0), segment.get("end", 0.0), segment.get("text", "")
        else:
            start, end, text = getattr(segment, "start", 0.0), getattr(segment, "end", 0.0), getattr(segment, "text", "")
        speaker_entry = speakers[index] if index < len(speakers) else "S0"
        if isinstance(speaker_entry, dict):
            speaker = speaker_entry.get("speaker", "S0")
        else:
            speaker = str(speaker_entry)
        raw.append({"start": float(start), "end": float(end), "text": str(text), "speaker": speaker})
    notes = build_meeting_notes(raw)
    notes["feature_id"] = FEATURE_ID
    return notes
