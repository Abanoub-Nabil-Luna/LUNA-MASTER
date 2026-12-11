# -*- coding: utf-8 -*-
"""Catalog feature: LOKY-122 (الإخراج الصوتي السينمائي).

تحويل خطة سرد نصية إلى مقاطع صوتية مؤقتة بأسلوب سينمائي باستخدام Piper TTS
(MIT) كاعتمادية اختيارية مع تحميل مؤجّل. المنطق التحريري (تقسيم الجمل، فترات
الصمت، إعدادات الأسلوب، تجميع المخرجات) Python خالص مُختبَر — يعمل عبر حقن
مُخلّق صوتي وهمي بدون تثبيت Piper.

قاعدة الصدق في هذا المحرك:
- بدون الحزمة الاختيارية أو ملف الصوت: حالة unavailable_needs_setup — لا صمت
  يُقدَّم كصوت ولا ادعاء توليد.
- الوحدة تُنتج ملفات صوتية محلية فقط داخل مجلد يمرره المستدعي؛ لا شبكة ولا
  خدمات سحابية، والنص لا يخرج من الجهاز.

الإعداد الموثق (مرة واحدة):
1) python -m pip install piper-tts  (قسم الصوت في requirements-optional.txt)
2) تنزيل صوت Piper مرة واحدة (نماذج MIT) وتحديد مساره عبر LUNA_PIPER_VOICE.
"""
from __future__ import annotations

import os
import re
import wave
from pathlib import Path

FEATURE_ID = "LOKY-122"
FEATURE_NAME = "الإخراج الصوتي السينمائي"

SETUP_GUIDE = [
    "1) python -m pip install -r requirements-optional.txt (قسم الصوت: piper-tts).",
    "2) نزّل صوت Piper (نماذج MIT) وحدد مساره في LUNA_PIPER_VOICE.",
]

STATE_OK = "ok"
STATE_NEEDS_SETUP = "unavailable_needs_setup"
STATE_EMPTY = "error_no_text"

STYLES = {
    "formal": {"pause_ms": 350, "rate_hint": "متوسط وثابت", "length_scale": 1.0},
    "warm": {"pause_ms": 280, "rate_hint": "أهدأ قليلًا", "length_scale": 1.05},
    "dramatic": {"pause_ms": 550, "rate_hint": "بطيء مع وقفات", "length_scale": 1.15},
    "tutorial": {"pause_ms": 420, "rate_hint": "واضح ومتمهل", "length_scale": 1.1},
}

_SENTENCE_SPLIT = re.compile(r"(?<=[.!؟?])\s+")


def split_segments(text: str) -> list[str]:
    cleaned = re.sub(r"\s+", " ", str(text or "").strip())
    if not cleaned:
        return []
    return [segment.strip() for segment in _SENTENCE_SPLIT.split(cleaned) if segment.strip()]


def plan_narration(text: str, style: str = "formal") -> dict:
    preset = STYLES.get(str(style or "").strip(), None)
    if preset is None:
        return {
            "state": "error_unknown_style",
            "reason_ar": f"أسلوب غير معروف: {style}. المتاح: {sorted(STYLES)}",
        }
    segments = split_segments(text)
    if not segments:
        return {"state": STATE_EMPTY, "reason_ar": "لا يوجد نص للسرد."}
    plan = []
    cursor_ms = 0
    for index, segment in enumerate(segments):
        words = len(segment.split())
        duration_ms = int(max(600, words * 380 * preset["length_scale"]))
        pause_after_ms = preset["pause_ms"] if index < len(segments) - 1 else 0
        plan.append({
            "index": index,
            "text": segment,
            "words": words,
            "start_ms": cursor_ms,
            "duration_ms": duration_ms,
            "pause_after_ms": pause_after_ms,
        })
        cursor_ms += duration_ms + pause_after_ms
    return {
        "state": "ok",
        "style": style,
        "style_settings": dict(preset),
        "segments": plan,
        "total_ms": cursor_ms,
        "segment_count": len(plan),
    }


def synth_segments(piper_loader, voice_path: str, plan: dict, output_dir: str | Path) -> dict:
    if not plan.get("segments"):
        return {"state": plan.get("state", STATE_EMPTY), "reason_ar": plan.get("reason_ar", "")}
    voice = Path(str(voice_path or os.environ.get("LUNA_PIPER_VOICE", "") or ""))
    try:
        synth = piper_loader()
    except Exception as exc:
        return {
            "state": STATE_NEEDS_SETUP,
            "setup_guide": SETUP_GUIDE,
            "reason_ar": f"تعذّر تحميل Piper: {exc}",
        }
    if synth is None or not voice.is_file():
        return {
            "state": STATE_NEEDS_SETUP,
            "setup_guide": SETUP_GUIDE,
            "reason_ar": (
                "Piper غير مثبّت أو مسار الصوت غير موجود — التثبيت اختياري والصوت محلي."
            ),
        }
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    produced = []
    for segment in plan["segments"]:
        target = out_dir / f"segment_{segment['index']:03d}.wav"
        synth(
            segment["text"],
            str(voice),
            str(target),
            length_scale=plan["style_settings"]["length_scale"],
        )
        produced.append({"index": segment["index"], "path": str(target)})
    return {
        "state": "ok",
        "voice": str(voice),
        "files": produced,
        "total_segments": len(produced),
    }


def wav_duration_ms(path: str | Path, frames_per_second: int = 22050) -> int:
    with wave.open(str(path), "rb") as handle:
        frames = handle.getnframes()
        rate = handle.getframerate() or frames_per_second
    return int(frames * 1000 / max(rate, 1))
