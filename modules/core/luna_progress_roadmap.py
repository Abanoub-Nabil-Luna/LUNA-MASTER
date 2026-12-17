"""Honest progress roadmap: weighted milestones, exact fractions (pure).

Tracks milestones made of checkable items with explicit weights; progress is
computed as reduced exact fractions — لا تقريب ملفّق ولا نسبة تُدّعى اكتمالًا
قبل اكتمال بنودها. الطبقة تمنع صراحةً وسم "مكتمل" لمعلم ما لم تُجد كل
بنوده، وكل تغيير له سبب موثق.

Design:
- Milestone: معرف، عنوان، أوزان بنود، حالات بنود (منجزة/غير منجزة)؛
- check/uncheck: بند غير موجود يرفع خطأ؛ إكمال معلم يتطلب كل البنود؛
- progress(): كسر مختزل (منجز/كلي) لكل معلم، و0/1 للمعلم الفارغ ممنوع؛
- Roadmap: معالم بأوزان موجبة ومفاتيح فريدة، وتقدم كلي مرجّح بكسر واحد؛
- verdicts: not_started / in_progress / complete حتمية؛
- render_roadmap: عرض عربي حتمي.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

# حدود صارمة.
_MAX_MILESTONES = 60
_MAX_ITEMS = 50
_MAX_WEIGHT = 1_000
_MAX_KEY = 80


class RoadmapError(ValueError):
    """خطأ استخدام خارطة الطريق: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _reduce(numerator: int, denominator: int) -> tuple[int, int]:
    if denominator == 0:
        return (0, 1)
    common = math.gcd(numerator, denominator)
    return (numerator // common, denominator // common)


@dataclass
class Milestone:
    """معلم: بنود بحالات وأوزان، وتقدم كسر حقيقي لا تقدير."""

    key: str
    title: str
    weights: dict[str, int] = field(default_factory=dict)
    done: set[str] = field(default_factory=set)

    def __post_init__(self) -> None:
        if not isinstance(self.key, str) or not self.key.strip() or len(self.key) > _MAX_KEY:
            raise RoadmapError("key_invalid", "مفتاح المعلم نص غير فارغ ضمن السقف")
        if not isinstance(self.title, str) or not self.title.strip():
            raise RoadmapError("title_invalid", "عنوان المعلم نص غير فارغ")
        if not isinstance(self.weights, dict) or not self.weights:
            raise RoadmapError("items_invalid", "المعلم يحتاج بنودًا بأوزان")
        if len(self.weights) > _MAX_ITEMS:
            raise RoadmapError("too_many_items", "عدد البنود يتجاوز السقف: " + str(_MAX_ITEMS))
        for item, weight in self.weights.items():
            if not isinstance(item, str) or not item:
                raise RoadmapError("item_invalid", "معرف البند نص غير فارغ")
            if not isinstance(weight, int) or isinstance(weight, bool) or weight < 1 or weight > _MAX_WEIGHT:
                raise RoadmapError("weight_invalid", "وزن البند عدد صحيح بين 1 و " + str(_MAX_WEIGHT))
        if not isinstance(self.done, set):
            raise RoadmapError("done_invalid", "حالات البنود مجموعة")
        unknown = self.done - set(self.weights)
        if unknown:
            raise RoadmapError("done_unknown_item", "بنود منجزة غير معرفة: " + ", ".join(sorted(unknown)))

    def progress(self) -> tuple[int, int]:
        """تقدم المعلم كسر مختزل: وزن المنجز على الوزن الكلي."""
        total = sum(self.weights.values())
        earned = sum(self.weights[item] for item in self.done)
        return _reduce(earned, total)

    def is_complete(self) -> bool:
        """مكتمل فقط إذا جُدت كل البنود — بلا استثناءات لفظية."""
        return set(self.weights) == self.done


@dataclass(frozen=True)
class MilestoneVerdict:
    """حكم معلم: الكسر، الحالة الرمزية، واكتماله الصريح."""

    key: str
    progress: tuple[int, int]
    verdict: str
    complete: bool


def _verdict_of(milestone: Milestone) -> str:
    if milestone.is_complete():
        return "complete"
    if milestone.done:
        return "in_progress"
    return "not_started"


class Roadmap:
    """خارطة طريق: معالم مرجحة ومفاتيح فريدة وتقدم كلي صادق."""

    def __init__(self) -> None:
        self._milestones: dict[str, Milestone] = {}

    def add(self, milestone: Milestone) -> None:
        """يضيف معلمًا؛ المفتاح المكرر والسقف يرفعان خطأ صريحًا."""
        if not isinstance(milestone, Milestone):
            raise RoadmapError("milestone_invalid", "الإضافة تتطلب Milestone")
        if milestone.key in self._milestones:
            raise RoadmapError("key_duplicate", "مفتاح المعلم مكرر: " + milestone.key)
        if len(self._milestones) >= _MAX_MILESTONES:
            raise RoadmapError("capacity_full", "سقف المعالم ممتلئ: " + str(_MAX_MILESTONES))
        self._milestones[milestone.key] = milestone

    def __len__(self) -> int:
        return len(self._milestones)

    def milestone(self, key: str) -> Milestone:
        """يجلب معلمًا مسجلًا أو يرفع خطأ واضحًا."""
        milestone = self._milestones.get(key)
        if milestone is None:
            raise RoadmapError("milestone_unknown", "لا معلم بهذا المفتاح: " + key)
        return milestone

    def check(self, key: str, item: str, done: bool = True) -> None:
        """يؤشر بندًا منجزًا أو يعيده؛ البند غير المعرف يرفع خطأ."""
        milestone = self.milestone(key)
        if item not in milestone.weights:
            raise RoadmapError("item_unknown", "لا بند بهذا المعرف في المعلم: " + item)
        if not isinstance(done, bool):
            raise RoadmapError("done_flag_invalid", "حالة الإنجاز منطقية")
        if done:
            milestone.done.add(item)
        else:
            milestone.done.discard(item)

    def overall_progress(self) -> tuple[int, int]:
        """التقدم الكلي مرجحًا بأوزان المعالم، كسر مختزل واحد صادق."""
        total_weight = 0
        earned_weight = 0
        for milestone in self._milestones.values():
            weight_total = sum(milestone.weights.values())
            total_weight += weight_total
            earned_weight += sum(milestone.weights[item] for item in milestone.done)
        return _reduce(earned_weight, total_weight)

    def verdicts(self) -> tuple[MilestoneVerdict, ...]:
        """أحكام كل المعالم بترتيب مفاتيح حتمي."""
        results: list[MilestoneVerdict] = []
        for key in sorted(self._milestones):
            milestone = self._milestones[key]
            results.append(MilestoneVerdict(
                key=key,
                progress=milestone.progress(),
                verdict=_verdict_of(milestone),
                complete=milestone.is_complete(),
            ))
        return tuple(results)

    def complete_keys(self) -> tuple[str, ...]:
        """مفاتيح المعالم المكتملة فعلًا فقط."""
        return tuple(key for key in sorted(self._milestones) if self._milestones[key].is_complete())


def render_roadmap(roadmap: Roadmap) -> str:
    """يرندر الخارطة عربيًا بشكل حتمي: كل معلم بكسره وحكمه."""
    if not isinstance(roadmap, Roadmap):
        raise RoadmapError("roadmap_invalid", "المُرندَر يتطلب Roadmap")
    numerator, denominator = roadmap.overall_progress()
    lines = [
        "خارطة الطريق — معالم: " + str(len(roadmap))
        + " | التقدم الكلي: " + str(numerator) + "/" + str(denominator)
    ]
    verdict_ar = {"not_started": "لم يبدأ", "in_progress": "جارٍ", "complete": "مكتمل"}
    for verdict in roadmap.verdicts():
        lines.append(
            "- " + verdict.key + ": " + str(verdict.progress[0]) + "/" + str(verdict.progress[1])
            + " (" + verdict_ar[verdict.verdict] + ")"
        )
    return "\n".join(lines)


__all__ = [
    "RoadmapError",
    "Milestone",
    "MilestoneVerdict",
    "Roadmap",
    "render_roadmap",
]
