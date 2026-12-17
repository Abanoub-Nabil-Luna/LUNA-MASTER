# -*- coding: utf-8 -*-
"""قبول المسارات (النظام 5) — سياسة مسارات خالصة قبل أي لمس قرص.

خط الحماية الأول: أي مسار يقترب من عمليات قراءة/كتابة يمر من هنا —
قواعد صريحة للمسارات المحلية وUNC، ورفض مبكر للمزيف والمتسلق،
ومطابقة جذر مسموح اختياري. لا قرص ولا I/O: سياسة نصوص فقط.

العقد:
- المسار المحلي المقبول: محرك مفرد X:\... أو مسار نسبي مؤهل دون قفز.
- UNC المقبول: \\\\server\\share\\... بمشاركة صريحة — لا جذر عمياء.
- ممنوع حتمًا: قفزات '..' تخرج عن الجذر، بدائل بيئة %VAR%، محارف
  توجيه، أحرف محجوزة ويندوز في الأسماء، وأسماء أجهزة DOS القديمة.
- allow_root يقيّد كل شيء تحت جذر واحد إن مرر — أمان نطاق المهمة.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

__all__ = ["PathVerdict", "accept_path", "accept_many", "is_unc", "UNC_PREFIX"]

UNC_PREFIX = "\\\\"
_RESERVED_NAMES = {"con", "prn", "aux", "nul"} | {f"com{i}" for i in range(1, 10)} | {f"lpt{i}" for i in range(1, 10)}
_FORBIDDEN_CHARS = set('<>:"|?*')


@dataclass(frozen=True)
class PathVerdict:
    """حكم مسار واحد: مقبول/مرفوض + أسباب نصية قابلة للعرض."""

    path: str
    accepted: bool
    reasons: tuple

    @property
    def ok(self) -> bool:
        return self.accepted


def is_unc(path: str) -> bool:
    """هل يبدأ المسار ببادئة UNC صحيحة (شرطتان خلفيتان)."""
    return str(path).startswith(UNC_PREFIX)


def _segments(path: str) -> list:
    """شرائح المسار بعد التطبيع الظاهري — بدون محركات أو بادئات."""
    cleaned = path.replace("/", "\\")
    return [seg for seg in cleaned.split("\\") if seg not in ("", ".")]


def accept_path(
    path: str,
    allow_root: str | None = None,
    allow_unc: bool = True,
) -> PathVerdict:
    """يحكم على مسار واحد وفق السياسة — لا لمس قرص إطلاقًا."""
    text = str(path).strip()
    reasons: list = []
    if not text:
        return PathVerdict(path=path, accepted=False, reasons=("مسار فارغ",))

    unc = is_unc(text)
    if unc and not allow_unc:
        reasons.append("UNC ممنوع في هذه المهمة")

    if any(ch in text for ch in _FORBIDDEN_CHARS):
        reasons.append("محارف محجوزة ويندوز في المسار")
    if any(ch in text for ch in "%$"):
        reasons.append("بدائل بيئة/متغيرات ممنوعة هنا")
    if any(ch in text for ch in "&|><^"):
        reasons.append("محارف توجيه أوامر ممنوعة")

    segments = _segments(text)
    lowered = [seg.lower() for seg in segments]
    for seg in lowered:
        stem = seg.split(".")[0]
        if stem in _RESERVED_NAMES:
            reasons.append(f"اسم جهاز DOS محجوز: {seg}")
            break

    if not unc:
        has_drive = len(segments) > 0 and len(segments[0]) == 2 and segments[0][1] == ":"
        if has_drive and segments[0][0].lower() not in "abcdefghijklmnopqrstuvwxyz":
            reasons.append(f"محرك غير مفهوم: {segments[0]}")
        if ".." in lowered:
            reasons.append("قفزة '..' داخل المسار ممنوعة")
        if allow_root and not has_drive:
            reasons.append("مسار نسبي لا يقبل ضمن جذر مسموح")
    else:
        if len(segments) < 3:
            reasons.append("UNC بلا مشاركة صريحة (\\\\server\\share\\...) مرفوض")
        if ".." in lowered:
            reasons.append("قفزة '..' داخل UNC ممنوعة")

    if allow_root and not reasons:
        root_norm = str(allow_root).strip().replace("/", "\\").rstrip("\\").lower()
        path_norm = text.replace("/", "\\").rstrip("\\").lower()
        if not (path_norm == root_norm or path_norm.startswith(root_norm + "\\")):
            reasons.append("المسار خارج الجذر المسموح")

    return PathVerdict(path=text, accepted=not reasons, reasons=tuple(reasons))


def accept_many(
    paths: Iterable,
    allow_root: str | None = None,
    allow_unc: bool = True,
) -> dict:
    """يحكم دفعة مسارات — تقرير مجمّع: مقبولون ومرفوضون بعدّادات."""
    accepted: list = []
    rejected: list = []
    for path in paths:
        verdict = accept_path(path, allow_root=allow_root, allow_unc=allow_unc)
        if verdict.ok:
            accepted.append(verdict)
        else:
            rejected.append(verdict)
    return {
        "accepted": accepted,
        "rejected": rejected,
        "counts": {"accept": len(accepted), "reject": len(rejected)},
    }
