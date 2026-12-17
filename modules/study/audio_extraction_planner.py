# -*- coding: utf-8 -*-
"""مخطط استخراج الصوت (النظام 9) — تخطيط مقاطع خالص قبل التنفيذ الحي.

خط الصور/الصوت يحتاج خطة استخراج صريحة: من أين إلى أين، بأي جودة،
وبأي تسمية — هذه الوحدة تبني الخطة من طلب المستخدم (مدة ملف، تفضيلات)،
تتحقق من الحدود، وتقسم المقاطع الطويلة لأجزاء آمنة — بلا فك تشفير هنا.

العقد:
- الملفات بامتدادات مسموحة فقط (mp3/wav/m4a/ogg/flac) — الرفض مبكر.
- التقسيم: مقاطع بطول ثابت مع تراكب ثوانٍ معلن؛ آخر مقطع يبقى كاملًا.
- التسمية: base_partNN.ext — حتمية وقابلة للفرز حرفيًا.
- حدود الجودة: mono/stereo + معدل عينة من القائمة المسموحة.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

__all__ = [
    "ALLOWED_EXTENSIONS",
    "ALLOWED_SAMPLE_RATES",
    "ExtractionPlan",
    "plan_extraction",
    "segment_plan",
]

ALLOWED_EXTENSIONS = (".mp3", ".wav", ".m4a", ".ogg", ".flac")
ALLOWED_SAMPLE_RATES = (8000, 16000, 22050, 44100, 48000)


class PlanError(ValueError):
    """خطة استخراج غير صالحة — فشل مبكر بأسباب نصية."""


@dataclass(frozen=True)
class ExtractionPlan:
    """خطة استخراج كاملة: ملف + مقاطع + جودة مطلوبة."""

    source_name: str
    duration_seconds: float
    segments: tuple
    channels: str
    sample_rate: int

    def __post_init__(self) -> None:
        if self.duration_seconds <= 0:
            raise PlanError("مدة غير موجبة")
        if self.channels not in ("mono", "stereo"):
            raise PlanError(f"قناة غير معروفة: {self.channels!r}")
        if self.sample_rate not in ALLOWED_SAMPLE_RATES:
            raise PlanError(f"معدل عينة خارج المسموح: {self.sample_rate}")


def _validate_source(name: str) -> str:
    text = str(name).strip()
    if not text:
        raise PlanError("اسم الملف مطلوب")
    lowered = text.lower()
    if not lowered.endswith(ALLOWED_EXTENSIONS):
        raise PlanError(f"امتداد غير مسموح: {text!r}")
    if any(ch in text for ch in '<>:"|?*') or ".." in text:
        raise PlanError(f"اسم ملف فيه محارف غير آمنة: {text!r}")
    return text


def segment_plan(
    duration_seconds: float,
    part_seconds: int = 600,
    overlap_seconds: int = 5,
) -> tuple:
    """يقسم مدة إلى مقاطع (start, end) بتراكب معلن — آخر مقطع يلمس النهاية."""
    if duration_seconds <= 0:
        raise PlanError("مدة غير موجبة")
    if part_seconds < 10:
        raise PlanError("طول المقطع لا يقل عن 10 ثوانٍ")
    if not (0 <= overlap_seconds < part_seconds / 2):
        raise PlanError("تراكب غير منطقي: 0 ≤ overlap < نصف المقطع")
    segments: list = []
    step = part_seconds - overlap_seconds
    start = 0.0
    while start < duration_seconds - 1e-9:
        end = min(start + part_seconds, duration_seconds)
        segments.append((round(start, 3), round(end, 3)))
        if end >= duration_seconds:
            break
        start += step
    return tuple(segments)


def plan_extraction(
    source_name: str,
    duration_seconds: float,
    channels: str = "mono",
    sample_rate: int = 16000,
    part_seconds: int = 600,
    overlap_seconds: int = 5,
) -> ExtractionPlan:
    """يبني خطة كاملة متحققًا — التقرير جاهز للمنفذ الحي فوقه."""
    safe_name = _validate_source(source_name)
    segments = segment_plan(duration_seconds, part_seconds, overlap_seconds)
    return ExtractionPlan(
        source_name=safe_name,
        duration_seconds=float(duration_seconds),
        segments=segments,
        channels=channels,
        sample_rate=sample_rate,
    )


def plan_file_names(plan: ExtractionPlan) -> list:
    """أسماء مخرجات حتمية: base_part01.ext — قابلة للفرز النصي الصحيح."""
    stem = plan.source_name.rsplit(".", 1)[0]
    ext = plan.source_name.rsplit(".", 1)[1].lower()
    width = max(2, len(str(len(plan.segments))))
    return [f"{stem}_part{index + 1:0{width}d}.{ext}" for index in range(len(plan.segments))]
