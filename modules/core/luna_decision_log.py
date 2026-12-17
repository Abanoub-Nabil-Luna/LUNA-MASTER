"""Append-only decision log with documented rejected alternatives (pure).

Records every material decision the way honest engineering logs should:
القرار، من قرره، سببه، بدائله المرفوضة وسبب رفض كل بديل. لا تعديل ولا حذف
بعد الإلحاق، والسجل مقيّد بسقف، والاستعلام حتمي (حسب الموضوع أو الممثل).

Design:
- RejectedAlternative: بديل + سبب رفض غير فارغ؛
- DecisionEntry: موضوع، قرار، ممثل، سبب، بدائل مرفوضة، طابع زمني؛
- DecisionLog.append: تحقق كامل (لا موضوع فارغ، لا قرار فارغ، لا بديل
  بلا سبب رفض) وسقف إدخالات مع إزاحة الأقدم (أرشيف المستدعي مسؤوليته)؛
- by_subject/by_actor: فلاتر حتمية بترتيب الإلحاق؛
- render_log: تقرير عربي حتمي.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# حدود صارمة.
_MAX_ENTRIES = 500
_MAX_SUBJECT = 120
_MAX_TEXT = 2_000
_MAX_ACTOR = 80
_MAX_ALTERNATIVES = 6


class DecisionLogError(ValueError):
    """خطأ استخدام سجل القرارات: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _validated_text(value: str, code: str, limit: int, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise DecisionLogError(code, label + " نص غير فارغ")
    if len(value) > limit:
        raise DecisionLogError(code, label + " أطول من السقف: " + str(limit))
    return value.strip()


@dataclass(frozen=True)
class RejectedAlternative:
    """بديل مرفوض: نص البديل وسبب الرفض غير الفارغ."""

    option: str
    rejected_because: str

    def __post_init__(self) -> None:
        self.option = _validated_text(self.option, "option_invalid", _MAX_TEXT, "نص البديل")
        self.rejected_because = _validated_text(self.rejected_because, "rejection_reason_invalid", _MAX_TEXT, "سبب الرفض")


@dataclass(frozen=True)
class DecisionEntry:
    """قرار موثق: موضوع، قرار، ممثل، سبب، وبدائل مرفوضة."""

    subject: str
    decision: str
    actor: str
    reason: str
    at_ms: int
    alternatives: tuple[RejectedAlternative, ...] = ()

    def __post_init__(self) -> None:
        self.subject = _validated_text(self.subject, "subject_invalid", _MAX_SUBJECT, "الموضوع")
        self.decision = _validated_text(self.decision, "decision_invalid", _MAX_TEXT, "القرار")
        self.actor = _validated_text(self.actor, "actor_invalid", _MAX_ACTOR, "الممثل")
        self.reason = _validated_text(self.reason, "reason_invalid", _MAX_TEXT, "السبب")
        if not isinstance(self.at_ms, int) or isinstance(self.at_ms, bool) or self.at_ms < 0:
            raise DecisionLogError("time_invalid", "الطابع الزمني عدد مللي غير سالب")
        if not isinstance(self.alternatives, tuple):
            raise DecisionLogError("alternatives_invalid", "البدائل مجموعة صفوف")
        if len(self.alternatives) > _MAX_ALTERNATIVES:
            raise DecisionLogError("too_many_alternatives", "البدائل تتجاوز السقف: " + str(_MAX_ALTERNATIVES))
        seen: set[str] = set()
        for alternative in self.alternatives:
            if not isinstance(alternative, RejectedAlternative):
                raise DecisionLogError("alternatives_invalid", "كل بديل يجب أن يكون RejectedAlternative")
            if alternative.option in seen:
                raise DecisionLogError("alternative_duplicate", "بديل مكرر: " + alternative.option)
            seen.add(alternative.option)


@dataclass
class _LogState:
    """حالة السجل: قائمة إلحاق فقط مع سقف."""

    entries: list[DecisionEntry] = field(default_factory=list)


class DecisionLog:
    """سجل قرارات ملحق فقط: بلا تعديل أو حذف بعد الواقع."""

    def __init__(self) -> None:
        self._state = _LogState()

    def __len__(self) -> int:
        return len(self._state.entries)

    def append(self, entry: DecisionEntry) -> None:
        """يلحق قرارًا متحققًا؛ السقف يزيح الأقدم (قرار أرشفته على المستدعي)."""
        if not isinstance(entry, DecisionEntry):
            raise DecisionLogError("entry_invalid", "الإلحاق يتطلب DecisionEntry")
        self._state.entries.append(entry)
        if len(self._state.entries) > _MAX_ENTRIES:
            del self._state.entries[0]

    def entries(self) -> tuple[DecisionEntry, ...]:
        """كل الإدخالات بترتيب الإلحاق."""
        return tuple(self._state.entries)

    def by_subject(self, subject: str) -> tuple[DecisionEntry, ...]:
        """قرارات موضوع واحد (تطابق تام بعد التطبيع) بترتيب الإلحاق."""
        normalized = _validated_text(subject, "subject_invalid", _MAX_SUBJECT, "الموضوع")
        return tuple(entry for entry in self._state.entries if entry.subject == normalized)

    def by_actor(self, actor: str) -> tuple[DecisionEntry, ...]:
        """قرارات ممثل واحد بترتيب الإلحاق."""
        normalized = _validated_text(actor, "actor_invalid", _MAX_ACTOR, "الممثل")
        return tuple(entry for entry in self._state.entries if entry.actor == normalized)

    def without_alternatives(self) -> tuple[DecisionEntry, ...]:
        """قرارات بلا بدائل موثقة — لمراجعة شفافية القرار لاحقًا."""
        return tuple(entry for entry in self._state.entries if not entry.alternatives)


def render_log(entries: tuple[DecisionEntry, ...]) -> str:
    """يرندر قرارات عربيًا بشكل حتمي: كل قرار بأسطر بدائله."""
    if not isinstance(entries, tuple):
        raise DecisionLogError("entries_invalid", "المُرندَر يتطلب مجموعة قرارات")
    lines = ["سجل القرارات — قرارات: " + str(len(entries))]
    for entry in entries:
        lines.append(
            "- [" + str(entry.at_ms) + "] " + entry.subject + " — " + entry.decision
            + " (بواسطة: " + entry.actor + "، بسبب: " + entry.reason + ")"
        )
        for alternative in entry.alternatives:
            lines.append("    × بديل مرفوض: " + alternative.option + " — " + alternative.rejected_because)
    return "\n".join(lines)


__all__ = [
    "DecisionLogError",
    "RejectedAlternative",
    "DecisionEntry",
    "DecisionLog",
    "render_log",
]
