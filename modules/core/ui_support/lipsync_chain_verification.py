# -*- coding: utf-8 -*-
"""التحقق من عقد سلسلة مزامنة الشفاه (TTS → Viseme → محرك السلوك).

المرحلة 5 من تدقيق VEIO: أدوات بناء الـvisemes موجودة، لكن المسار التشغيلي
من TTS كان يحتاج إثباتًا قابلًا للاختبار بلا جهاز. هذه الوحدة نقية بالكامل
(مكتبة قياسية فقط، بلا Qt أو شبكة أو صوت) وتوثّق العقد المشترك بين:

1. المنتِجون: ``build_viseme_timeline`` (Edge-TTS WordBoundary) و
   ``build_arabic_character_viseme_timeline`` (محاذاة WhisperX في loky_speech)
   و``build_approximate_viseme_timeline`` (البديل التقريبي عند غياب التوقيت).
2. الناقل: ``TTSWorker.viseme_ready`` ← ``voice_runtime._apply_async_tts_viseme_alignment``
   (يستبدل الخط الزمني فقط ما دام صوت هذا العامل هو المشغَّل حاليًا).
3. المستهلك: ``voice_runtime._update_luna_lipsync`` على ``player.positionChanged``
   → ``ev_avatar.set_viseme(viseme, weight)``.

``select_viseme_event`` و``viseme_weight_at`` نسخة مطابقة لمنطق الاختيار
والمظروف الزمني في المستهلك (أول حدث start <= position < end، ثم مظروف هبوط
عند الحواف بمعامل 0.18 وذروة 0.78). الاختبارات تُثبت أن أي خط زمني يمرّ من
``verify_viseme_timeline`` يعطي نفس النتائج على هذا المنطق، وأن كل تسمية
ينتجها أي مسار من المسارات الثلاثة مقبولة فعليًا في ``set_viseme``.

ملاحظة صادقة: هذا تحقق عقد المصدر والتوقيت، وليس اختبار جهاز سمعي؛ قبول
المزامنة بالنظر والأذن على ويندوز يبقى اختبار قبول منفصلًا معلّقًا.
"""
from __future__ import annotations

import math
from typing import Any

# مجموعة تسميات Oculus التي يقبلها set_viseme (القناة الدقيقة للفم).
OCULUS_VISEME_LABELS = frozenset({
    "PP", "FF", "TH", "DD", "KK", "CH", "SS", "NN", "RR",
    "AA", "E", "I", "O", "U",
})

# تسميات VRM الخمس (الأشكال الفموية الأساسية في محرك السلوك).
VRM_VISEME_LABELS = frozenset({"aa", "ih", "ee", "oh", "ou"})

# أسماء بديلة تقبلها set_viseme عبر خريطة _VISEMES في luna_avatar_behavior.
VISEME_ALIASES = frozenset({"a", "ah", "0", "i", "u", "oo", "e"})

# تسمية الصمت: set_viseme("SIL") تُصفّر الحركة (إغلاق الفم) وليست شكلًا فمويًا.
# مسار Edge-TTS ينتجها فعليًا للأصوات الحلقية (ء ه ح ع).
SILENCE_LABEL = "SIL"

# السماحية الافتراضية عند مقارنة آخر نهاية بمدة الصوت.
DURATION_TOLERANCE_DEFAULT_MS = 50.0

KNOWN_VISEME_LABELS = OCULUS_VISEME_LABELS | VRM_VISEME_LABELS | VISEME_ALIASES | {SILENCE_LABEL}


def normalize_viseme_label(label: Any) -> str:
    """طبّع التسمية بنفس منطق set_viseme (upper لـOculus، casefold لـVRM)."""
    raw = str(label or "").strip()
    key = raw.upper()
    if key in OCULUS_VISEME_LABELS or key == SILENCE_LABEL:
        return key
    return raw.casefold()


def label_is_accepted(label: Any) -> bool:
    """هل تقبل ``set_viseme`` هذه التسمية فعلًا (وليس تجاهلًا صامتًا)؟

    ``SIL`` مقبولة: تُصفّر حركة الفم بدل إنتاج شكل فموي.
    """
    normalized = normalize_viseme_label(label)
    if normalized == SILENCE_LABEL:
        return True
    return normalized in OCULUS_VISEME_LABELS or normalized in VRM_VISEME_LABELS or normalized in VISEME_ALIASES


def verify_viseme_timeline(
    timeline: Any,
    *,
    audio_duration_ms: float | None = None,
    duration_tolerance_ms: float = DURATION_TOLERANCE_DEFAULT_MS,
) -> dict:
    """تحقق من شكل الخط الزمني وتوافقه مع عقد المستهلك.

    يعيد قاموس تقرير: ``ok`` (لا أخطاء), ``errors`` (تكسر العقد), ``warnings``
    (لا تكسر العقد لكنها تستحق النظر: ترتيب غير مرتّب أو تجاوز مدة الصوت),
    و``stats`` (عدد الأحداث، التسميات، المدى الزمني).
    """
    errors: list[str] = []
    warnings: list[str] = []

    if not isinstance(timeline, (list, tuple)):
        errors.append("الخط الزمني ليس قائمة.")
        return {"ok": False, "errors": errors, "warnings": warnings, "stats": {}}

    if not timeline:
        # الخط الزمني الفارغ مسموح: يعني المسار التقريبي أو غياب التوقيت،
        # والمستهلك يتعامل معه بإسكات الفم.
        return {"ok": True, "errors": errors, "warnings": warnings,
                "stats": {"events": 0, "labels": {}, "start_ms": None, "end_ms": None}}

    labels: dict[str, int] = {}
    min_start: float | None = None
    max_end: float | None = None
    previous_start: float | None = None

    for index, event in enumerate(timeline):
        prefix = f"الحدث {index}: "
        if not isinstance(event, dict):
            errors.append(prefix + "ليس قاموسًا.")
            continue
        raw_start = event.get("start_ms")
        raw_end = event.get("end_ms")
        try:
            start = float(raw_start)
            end = float(raw_end)
        except (TypeError, ValueError):
            errors.append(prefix + "start_ms/end_ms غير رقميين.")
            continue
        if not (math.isfinite(start) and math.isfinite(end)):
            errors.append(prefix + "التوقيت ليس عددًا نهائيًا (NaN/Inf).")
            continue
        if start < 0.0:
            errors.append(prefix + f"بداية سالبة ({start}).")
        if end <= start:
            errors.append(prefix + f"النهاية {end} ليست بعد البداية {start}.")
            continue
        label = normalize_viseme_label(event.get("viseme"))
        if not label_is_accepted(event.get("viseme")):
            errors.append(prefix + f"تسمية viseme غير معروفة عند المستهلك: {event.get('viseme')!r}.")
        labels[label] = labels.get(label, 0) + 1
        min_start = start if min_start is None else min(min_start, start)
        max_end = end if max_end is None else max(max_end, end)
        if previous_start is not None and start < previous_start:
            warnings.append(
                f"الحدث {index}: بداية {start} قبل بداية الحدث السابق {previous_start} "
                "(الخط غير مرتّب؛ المستهلك يأخذ أول تطابق فقط)."
            )
        previous_start = start

    if audio_duration_ms is not None:
        try:
            duration = float(audio_duration_ms)
            if math.isfinite(duration) and duration > 0.0 and max_end is not None:
                if max_end > duration + max(0.0, float(duration_tolerance_ms)):
                    warnings.append(
                        f"آخر نهاية {max_end} تتجاوز مدة الصوت {duration} "
                        f"أكثر من سماحية {duration_tolerance_ms}ms."
                    )
        except (TypeError, ValueError):
            warnings.append("audio_duration_ms غير رقمي؛ تخطيت فحص الحدود.")

    return {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "stats": {
            "events": len(timeline),
            "labels": labels,
            "start_ms": min_start,
            "end_ms": max_end,
        },
    }


def select_viseme_event(timeline: Any, position_ms: Any) -> dict | None:
    """نسخة مطابقة لقاعدة الاختيار في ``_update_luna_lipsync`` (أول تطابق)."""
    try:
        position = float(position_ms)
    except (TypeError, ValueError):
        return None
    for event in timeline or []:
        if not isinstance(event, dict):
            continue
        try:
            start = float(event.get("start_ms", 0.0))
            end = float(event.get("end_ms", 0.0))
        except (TypeError, ValueError):
            continue
        if start <= position < end:
            return event
    return None


def viseme_weight_at(event: dict, position_ms: Any) -> float:
    """نسخة مطابقة لمظروف الحواف في المستهلك: ذروة 0.78 وهوامش 18%."""
    try:
        position = float(position_ms)
        start = float(event.get("start_ms", 0.0))
        end = float(event.get("end_ms", 0.0))
    except (TypeError, ValueError, AttributeError):
        return 0.0
    if not (start <= position < end):
        return 0.0
    progress = max(0.0, min(1.0, (position - start) / max(1.0, end - start)))
    edge = min(1.0, progress / 0.18, (1.0 - progress) / 0.18)
    return max(0.0, min(1.0, 0.78 * edge))


def verify_chain_results(results: dict[str, Any], *, audio_duration_ms: float | None = None) -> dict:
    """تحقق من خطوط زمنية من عدة مسارات وتقاطع تسمياتها مع عقد المستهلك.

    ``results`` مثال: {"edge_tts": [...], "whisperx": [...], "approximate": [...]}.
    يعيد تقريرًا لكل مسار مع ``ok`` عام وتقرير ``labels`` الموحّد المقبول.
    """
    producers: dict[str, dict] = {}
    all_labels: set[str] = set()
    for name, timeline in (results or {}).items():
        report = verify_viseme_timeline(timeline, audio_duration_ms=audio_duration_ms)
        producers[str(name)] = report
        for label in (report.get("stats", {}) or {}).get("labels", {}):
            all_labels.add(label)
    return {
        "ok": all(report["ok"] for report in producers.values()),
        "producers": producers,
        "labels": sorted(all_labels),
        "labels_accepted": all(label_is_accepted(label) for label in all_labels),
    }


__all__ = [
    "OCULUS_VISEME_LABELS",
    "VRM_VISEME_LABELS",
    "VISEME_ALIASES",
    "SILENCE_LABEL",
    "DURATION_TOLERANCE_DEFAULT_MS",
    "KNOWN_VISEME_LABELS",
    "normalize_viseme_label",
    "label_is_accepted",
    "verify_viseme_timeline",
    "select_viseme_event",
    "viseme_weight_at",
    "verify_chain_results",
]
