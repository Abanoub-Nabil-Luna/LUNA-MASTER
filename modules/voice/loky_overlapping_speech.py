"""Catalog feature: LOKY-119 (فهم الكلام المتداخل).

محرّك فهم الكلام المتداخل: كشف تداخل المتحدثين وفصل أدوارهم على تسجيل صوتي
محلي، باعتماديات اختيارية (pyannote-audio MIT و whisperX BSD-2-Clause)
وتحميل مؤجل. التطبيق يعمل كاملًا بدون هذه الحزم.

قاعدة الصدق في هذا المحرك:
- بدون الحزم الاختيارية أو النموذج المحلي: الحالة unavailable_needs_setup
  مع دليل إعداد واضح — لا نتائج وهمية ولا ادعاء تشغيل.
- مع الحزم: التحليل محلي بالكامل (نماذج مخزنة محليًا ووضع offline)،
  ولا يخرج أي صوت أو نص من الجهاز.

الإعداد الموثق (مرة واحدة):
1) python -m pip install -r requirements-optional.txt  (قسم الصوت متعدد المتحدثين)
2) نماذج pyannote تحتاج موافقة ترخيص من HuggingFace وتنزيلًا يدويًا، أو
   حدد مسارًا محليًا جاهزًا في LOKY_PYANNOTE_MODEL.
3) البيئات: LOKY_PYANNOTE_MODEL، LOKY_WHISPERX_MODEL، LOKY_WHISPER_LANGUAGE،
   LOKY_WHISPER_DEVICE، HF_HUB_OFFLINE=1.
"""
from __future__ import annotations

import os
import wave
from pathlib import Path

FEATURE_ID = "LOKY-119"
FEATURE_NAME = "فهم الكلام المتداخل"

SETUP_GUIDE = [
    "1) python -m pip install -r requirements-optional.txt (قسم الصوت متعدد المتحدثين).",
    "2) ضع نموذج pyannote محليًا واضبط LOKY_PYANNOTE_MODEL لمساره (تنزيل يدوي واحد).",
    "3) اختياري: LOKY_WHISPERX_MODEL لتفريغ نصي بطوابع زمنية عبر whisperX.",
    "4) ضع HF_HUB_OFFLINE=1 بعد التنزيل لضمان العمل بلا شبكة.",
]


def _load_pyannote():
    """تحميل مؤجل لـ pyannote.audio — يعيد None إذا لم تكن الحزمة مثبتة."""
    try:
        from pyannote.audio import Pipeline  # type: ignore
        return Pipeline
    except Exception:
        return None


def _load_whisperx():
    """تحميل مؤجل لـ whisperX — يعيد None إذا لم تكن الحزمة مثبتة."""
    try:
        import whisperx  # type: ignore
        return whisperx
    except Exception:
        return None


def deps_available(pyannote_loader=None, whisperx_loader=None) -> dict:
    """تقرير صادق عن توفر الاعتماديات الاختيارية في هذه البيئة."""
    pyannote_loader = pyannote_loader or _load_pyannote
    whisperx_loader = whisperx_loader or _load_whisperx
    result = {}
    for name, loader in (("pyannote", pyannote_loader), ("whisperx", whisperx_loader)):
        try:
            result[name] = loader() is not None
        except Exception:
            result[name] = False
    return result


def inspect_wav(path) -> dict | None:
    """فحص ملف WAV بمكتبة wave القياسية — يعيد None إذا لم يكن WAV سليمًا."""
    try:
        with wave.open(str(path), "rb") as w:
            rate = w.getframerate()
            frames = w.getnframes()
            return {
                "sample_rate": rate,
                "channels": w.getnchannels(),
                "frames": frames,
                "duration_seconds": round(frames / rate, 3) if rate else 0.0,
            }
    except (wave.Error, EOFError, OSError):
        return None


def merge_overlap(segments) -> list:
    """حساب نطاقات التداخل بين متحدثين مختلفين — منطق Python خالص قابل للاختبار."""
    ordered = sorted(
        (s for s in segments if float(s.get("end", 0)) > float(s.get("start", 0))),
        key=lambda s: float(s["start"]),
    )
    spans = []
    for i, a in enumerate(ordered):
        for b in ordered[i + 1:]:
            if float(b["start"]) >= float(a["end"]):
                break
            if a.get("speaker") == b.get("speaker"):
                continue
            lo = max(float(a["start"]), float(b["start"]))
            hi = min(float(a["end"]), float(b["end"]))
            if hi > lo:
                spans.append((lo, hi))
    merged: list = []
    for lo, hi in sorted(spans):
        if merged and lo <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
        else:
            merged.append((lo, hi))
    return [
        {"start": round(lo, 3), "end": round(hi, 3), "duration": round(hi - lo, 3)}
        for lo, hi in merged
    ]


def summarize(segments, overlaps) -> str:
    """ملخص عربي صادق لنتيجة التحليل."""
    speakers = sorted({str(s.get("speaker", "SPEAKER_00")) for s in segments})
    total = round(sum(o["duration"] for o in overlaps), 3)
    lines = [
        "عدد المتحدثين المرصودين: " + str(len(speakers)),
        "عدد مقاطع الكلام: " + str(len(segments)),
        "عدد نطاقات التداخل: " + str(len(overlaps)),
        "إجمالي زمن التداخل بالثواني: " + str(total),
    ]
    if overlaps:
        lines.append("توجد تداخل حقيقي بين متحدثين مختلفين — راجع نطاقات overlaps.")
    else:
        lines.append("لا يوجد تداخل بين متحدثين مختلفين في هذا التسجيل.")
    return "\n".join(lines)


def diarize_with_pyannote(path, env, pipeline_cls) -> list:
    """فصل المتحدثين بنموذج pyannote محلي فقط — يرفع خطأ صريحًا عند غياب الإعداد."""
    model = str(env.get("LOKY_PYANNOTE_MODEL", "")).strip()
    if not model:
        raise RuntimeError(
            "LOKY_PYANNOTE_MODEL غير مضبوط: حدد مسار نموذج pyannote محليًا (تنزيل يدوي مرة واحدة)."
        )
    pipeline = pipeline_cls.from_pretrained(model)
    annotation = pipeline(str(path))
    segments = []
    for turn, _label, speaker in annotation.itertracks(yield_label=True):
        segments.append(
            {
                "speaker": str(speaker),
                "start": round(float(turn.start), 3),
                "end": round(float(turn.end), 3),
            }
        )
    return segments


def transcribe_with_whisperx(path, env, wx) -> list:
    """تفريغ بطوابع زمنية عبر whisperX — كخطة بديلة عندما لا يتوفر pyannote."""
    model_name = str(env.get("LOKY_WHISPERX_MODEL", "")).strip() or "small"
    language = str(env.get("LOKY_WHISPER_LANGUAGE", "ar")).strip() or "ar"
    device = str(env.get("LOKY_WHISPER_DEVICE", "cpu")).strip() or "cpu"
    model = wx.load_model(model_name, device)
    audio = wx.load_audio(str(path))
    result = model.transcribe(audio, language=language)
    segments = []
    for seg in result.get("segments", []):
        segments.append(
            {
                "speaker": "SPEAKER_00",
                "start": round(float(seg.get("start", 0.0)), 3),
                "end": round(float(seg.get("end", 0.0)), 3),
                "text": str(seg.get("text", "")),
            }
        )
    return segments


def analyze(wav_path, *, pyannote_loader=None, whisperx_loader=None, env=None) -> dict:
    """تحليل تسجيل محلي: فصل متحدثين + نطاقات تداخل، بحالات صادقة دائمًا.

    الحالات الممكنة:
    - error_missing_file: المسار غير موجود.
    - error_invalid_wav: الملف موجود لكنه ليس WAV سليمًا.
    - unavailable_needs_setup: الاعتماديات/النموذج غير مهيأة — مع دليل الإعداد.
    - ok: تحليل ناجح (segments + overlaps + summary).
    - no_speech_found: التحليل نجح ولم يرصد كلامًا.
    """
    env = dict(os.environ if env is None else env)
    path = Path(wav_path)
    if not path.exists():
        return {
            "status": "error_missing_file",
            "feature": FEATURE_ID,
            "error": "الملف غير موجود: " + str(path),
            "segments": [],
            "overlaps": [],
        }
    info = inspect_wav(path)
    if info is None:
        return {
            "status": "error_invalid_wav",
            "feature": FEATURE_ID,
            "error": "الملف ليس WAV سليمًا: " + str(path),
            "segments": [],
            "overlaps": [],
        }

    deps = deps_available(pyannote_loader, whisperx_loader)
    errors: list = []
    segments: list = []
    engine = None

    if deps["pyannote"]:
        pipeline_cls = pyannote_loader() if pyannote_loader else _load_pyannote()
        try:
            segments = diarize_with_pyannote(path, env, pipeline_cls)
            engine = "pyannote"
        except Exception as exc:  # noqa: BLE001 — الحالة تُرحَّل بأمانة
            errors.append("pyannote: " + str(exc))

    if not segments and deps["whisperx"]:
        wx = whisperx_loader() if whisperx_loader else _load_whisperx()
        try:
            segments = transcribe_with_whisperx(path, env, wx)
            engine = "whisperx"
        except Exception as exc:  # noqa: BLE001
            errors.append("whisperx: " + str(exc))

    if not segments and engine is None:
        return {
            "status": "unavailable_needs_setup",
            "feature": FEATURE_ID,
            "deps": deps,
            "errors": errors,
            "setup": SETUP_GUIDE,
            "wav": info,
            "segments": [],
            "overlaps": [],
        }

    overlaps = merge_overlap(segments)
    return {
        "status": "ok" if segments else "no_speech_found",
        "feature": FEATURE_ID,
        "engine": engine,
        "deps": deps,
        "errors": errors,
        "wav": info,
        "segments": segments,
        "overlaps": overlaps,
        "summary": summarize(segments, overlaps),
    }


__all__ = [
    "FEATURE_ID",
    "FEATURE_NAME",
    "SETUP_GUIDE",
    "analyze",
    "deps_available",
    "inspect_wav",
    "merge_overlap",
    "summarize",
    "transcribe_with_whisperx",
    "diarize_with_pyannote",
]
