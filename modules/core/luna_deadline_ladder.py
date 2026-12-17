"""Deadline ladder: multi-rung escalation schedules with injected clock (pure).

Tracks obligations (التزامات) each with a ladder of deadline rungs (تنبيه،
استحقاق، تصعيد) measured from an anchor timestamp; evaluates any number of
obligations at a caller-supplied now_ms and classifies each rung as pending,
due, or breached — بلا ساعة نظام خفية ولا جدولة خيوط. طبقة حسابية صرفة
تستهلكها طبقات التنبيهات والموافقات.

Design:
- DeadlineRung مجمّدة: اسم ضمن معجم، إزاحة بالمللي من مرساة الالتزام؛
- Obligation: مرساة + سلّم مرتب تصاعديًا بلا إزاحات مكررة؛
- evaluate(obligation, now_ms): حالة كل درجة + أول درجة مكسورة + المتبقي
  للدرجة القادمة؛
- LadderBoard: سجل التزامات محدود بمفاتيح فريدة وسقف، وتقييم جماعي حتمي؛
- render_board: تقرير عربي حتمي مرتب بالمفاتيح.
"""
from __future__ import annotations

from dataclasses import dataclass

# حدود ومعجم صريح.
_MAX_OBLIGATIONS = 300
_MAX_RUNGS = 6
_MAX_KEY = 80
_MAX_LADDER_SPAN_MS = 30 * 86_400_000  # شهر كامل أقصى امتداد للسلّم

_RUNG_NAMES = ("notice", "due", "escalate")

_STATE_PENDING = "pending"
_STATE_DUE = "due"
_STATE_BREACHED = "breached"


class LadderError(ValueError):
    """خطأ استخدام سلّم المواعيد: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class DeadlineRung:
    """درجة موعد واحدة: اسم وإزاحة عن المرساة."""

    name: str
    offset_ms: int

    def __post_init__(self) -> None:
        if self.name not in _RUNG_NAMES:
            raise LadderError("rung_name_invalid", "اسم الدرجة خارج المعجم: " + str(self.name))
        if not isinstance(self.offset_ms, int) or isinstance(self.offset_ms, bool) or self.offset_ms < 0:
            raise LadderError("rung_offset_invalid", "إزاحة الدرجة يجب أن تكون عدد مللي غير سالب")


@dataclass(frozen=True)
class Obligation:
    """التزام واحد: مفتاح، مرساة زمنية، وسلّم درجات مرتب تصاعديًا."""

    key: str
    anchor_ms: int
    rungs: tuple[DeadlineRung, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.key, str) or not self.key.strip() or len(self.key) > _MAX_KEY:
            raise LadderError("key_invalid", "مفتاح الالتزام نص غير فارغ ضمن السقف")
        if not isinstance(self.anchor_ms, int) or isinstance(self.anchor_ms, bool) or self.anchor_ms < 0:
            raise LadderError("anchor_invalid", "المرساة يجب أن تكون عدد مللي غير سالب")
        if not isinstance(self.rungs, tuple) or not self.rungs:
            raise LadderError("rungs_invalid", "السلّم يجب أن يكون مجموعة درجات غير فارغة")
        if len(self.rungs) > _MAX_RUNGS:
            raise LadderError("too_many_rungs", "عدد الدرجات يتجاوز السقف: " + str(_MAX_RUNGS))
        names = [rung.name for rung in self.rungs]
        if len(set(names)) != len(names):
            raise LadderError("rung_name_duplicate", "أسماء الدرجات يجب أن تكون فريدة")
        offsets = [rung.offset_ms for rung in self.rungs]
        if offsets != sorted(offsets):
            raise LadderError("rungs_unsorted", "درجات السلّم يجب أن تمرر مرتبة تصاعديًا")
        if offsets[-1] > _MAX_LADDER_SPAN_MS:
            raise LadderError("ladder_too_long", "امتداد السلّم يتجاوز السقف الزمني")


@dataclass(frozen=True)
class RungState:
    """حالة درجة عند لحظة التقييم: الاسم، الموعد المطلق، والحالة."""

    name: str
    deadline_ms: int
    state: str


@dataclass(frozen=True)
class ObligationVerdict:
    """حكم التزام: حالات الدرجات، أول مكسور، والمتبقي للدرجة القادمة."""

    key: str
    rung_states: tuple[RungState, ...]
    first_breached: str | None
    next_deadline_ms: int | None
    ms_until_next: int | None


def evaluate(obligation: Obligation, now_ms: int) -> ObligationVerdict:
    """يقيّم التزام عند زمن معين: كل درجة معلقة أو مستحقة أو مكسورة."""
    if not isinstance(obligation, Obligation):
        raise LadderError("obligation_invalid", "التقييم يتطلب Obligation")
    if not isinstance(now_ms, int) or isinstance(now_ms, bool) or now_ms < 0:
        raise LadderError("time_invalid", "الطابع الزمني يجب أن يكون عددًا صحيحًا غير سالب")
    states: list[RungState] = []
    first_breached: str | None = None
    next_deadline: int | None = None
    for rung in obligation.rungs:
        deadline = obligation.anchor_ms + rung.offset_ms
        if now_ms >= deadline:
            state = _STATE_BREACHED
            if first_breached is None:
                first_breached = rung.name
        elif now_ms + 1 >= deadline:
            state = _STATE_DUE
        else:
            state = _STATE_PENDING
        if state == _STATE_PENDING and next_deadline is None:
            next_deadline = deadline
        states.append(RungState(name=rung.name, deadline_ms=deadline, state=state))
    ms_until = (next_deadline - now_ms) if next_deadline is not None else None
    return ObligationVerdict(
        key=obligation.key,
        rung_states=tuple(states),
        first_breached=first_breached,
        next_deadline_ms=next_deadline,
        ms_until_next=ms_until,
    )


class LadderBoard:
    """لوحة التزامات: تسجيل بمفاتيح فريدة وتقييم جماعي حتمي."""

    def __init__(self) -> None:
        self._obligations: dict[str, Obligation] = {}

    def register(self, obligation: Obligation) -> None:
        """يسجل التزامًا؛ المفتاح المكرر والسقف يرفعان خطأ صريحًا."""
        if not isinstance(obligation, Obligation):
            raise LadderError("obligation_invalid", "التسجيل يتطلب Obligation")
        if obligation.key in self._obligations:
            raise LadderError("key_duplicate", "مفتاح الالتزام مسجل سابقًا: " + obligation.key)
        if len(self._obligations) >= _MAX_OBLIGATIONS:
            raise LadderError("capacity_full", "سقف الالتزامات ممتلئ: " + str(_MAX_OBLIGATIONS))
        self._obligations[obligation.key] = obligation

    def __len__(self) -> int:
        return len(self._obligations)

    def evaluate_all(self, now_ms: int) -> tuple[ObligationVerdict, ...]:
        """يقيّم كل الالتزامات بترتيب مفاتيح حتمي."""
        return tuple(evaluate(self._obligations[key], now_ms) for key in sorted(self._obligations))

    def breached_keys(self, now_ms: int) -> tuple[str, ...]:
        """مفاتيح الالتزامات التي كسرت أي درجة على الأقل، مرتبة."""
        breached = []
        for key in sorted(self._obligations):
            verdict = evaluate(self._obligations[key], now_ms)
            if verdict.first_breached is not None:
                breached.append(key)
        return tuple(breached)


_STATE_AR = {_STATE_PENDING: "معلقة", _STATE_DUE: "مستحقة الآن", _STATE_BREACHED: "مكسورة"}


def render_board(board: LadderBoard, now_ms: int) -> str:
    """يرندر اللوحة عربيًا بشكل حتمي: كل التزام بسطر درجاته."""
    if not isinstance(board, LadderBoard):
        raise LadderError("board_invalid", "المُرندَر يجب أن يكون LadderBoard")
    verdicts = board.evaluate_all(now_ms)
    lines = ["لوحة المواعيد — التزامات: " + str(len(verdicts)) + " | الآن: " + str(now_ms)]
    for verdict in verdicts:
        parts = [rung.name + ":" + _STATE_AR[rung.state] for rung in verdict.rung_states]
        lines.append("- " + verdict.key + " — " + ", ".join(parts))
    return "\n".join(lines)


__all__ = [
    "LadderError",
    "DeadlineRung",
    "Obligation",
    "RungState",
    "ObligationVerdict",
    "evaluate",
    "LadderBoard",
    "render_board",
]
