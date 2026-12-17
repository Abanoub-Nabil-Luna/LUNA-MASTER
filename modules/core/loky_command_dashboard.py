"""Command dashboard data model and deterministic text renderer (LUNA command center).

System #52 (command_center) audit gap: real-time visibility of command lifecycle
(submitted -> approval -> running -> finished) with bounded memory and no UI or
network dependency. This module is the pure data layer only:

- CommandRecord: frozen, validated lifecycle record.
- DashboardModel: bounded registry with fail-closed transitions, approval
  gating, capacity eviction of finished records only, and filtered queries.
- render_text(): deterministic Arabic text rendering for logs and CLI previews.

No I/O of any kind: clocks are injectable, storage is in-memory and bounded.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from enum import Enum
from typing import Any, Iterable, Mapping

__all__ = [
    "ApprovalState",
    "CommandCapacityError",
    "CommandDashboardError",
    "CommandRecord",
    "CommandStatus",
    "DashboardModel",
    "RiskLevel",
    "DEFAULT_MAX_RECORDS",
    "MAX_NAME_LENGTH",
    "MAX_NOTE_LENGTH",
    "render_text",
]

DEFAULT_MAX_RECORDS = 500
MAX_NAME_LENGTH = 80
MAX_NOTE_LENGTH = 200
_MAX_RECORDS_LIMIT = 100_000

_COMMAND_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,63}$")
_NAME_RE = re.compile(r"^\S(.*\S)?$")


class CommandDashboardError(ValueError):
    """خطأ في نموذج اللوحة مع رمز سبب قابل للفحص."""

    def __init__(self, reason: str, detail: str = "") -> None:
        super().__init__(f"{reason}" + (f": {detail}" if detail else ""))
        self.reason = reason


CommandCapacityError = CommandDashboardError


class CommandStatus(str, Enum):
    """دورة حياة الأمر — انتقالات صارمة مغلقة الفشل."""

    PENDING = "PENDING"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"


class ApprovalState(str, Enum):
    """حالة الموافقة المصاحبة للأمر."""

    NOT_REQUIRED = "NOT_REQUIRED"
    WAITING = "WAITING"
    GRANTED = "GRANTED"
    DENIED = "DENIED"


class RiskLevel(str, Enum):
    """مستوى الخطورة التصنيفي للأمر (يستخدم في الفلترة والعرض)."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


# انتقالات الحالة المسموحة — أي مسار آخر يُرفض صراحةً.
_ALLOWED_TRANSITIONS: "dict[CommandStatus, frozenset[CommandStatus]]" = {
    CommandStatus.PENDING: frozenset(
        {CommandStatus.AWAITING_APPROVAL, CommandStatus.RUNNING, CommandStatus.CANCELLED}
    ),
    CommandStatus.AWAITING_APPROVAL: frozenset(
        {CommandStatus.RUNNING, CommandStatus.REJECTED, CommandStatus.CANCELLED}
    ),
    CommandStatus.RUNNING: frozenset({CommandStatus.SUCCEEDED, CommandStatus.FAILED, CommandStatus.CANCELLED}),
    # الحالات النهائية: لا خروج منها إطلاقًا.
    CommandStatus.SUCCEEDED: frozenset(),
    CommandStatus.FAILED: frozenset(),
    CommandStatus.CANCELLED: frozenset(),
    CommandStatus.REJECTED: frozenset(),
}

_TERMINAL_STATUSES = frozenset(
    {CommandStatus.SUCCEEDED, CommandStatus.FAILED, CommandStatus.CANCELLED, CommandStatus.REJECTED}
)


@dataclass(frozen=True)
class CommandRecord:
    """سجل أمر مجمّد وlaufي متحقق من صحته عند الإنشاء."""

    command_id: str
    name: str
    risk: RiskLevel
    status: CommandStatus
    approval: ApprovalState
    submitted_at_ms: int
    updated_at_ms: int
    finished_at_ms: int | None = None
    duration_ms: int | None = None
    outcome_note: str = ""
    error_reason: str | None = None

    def __post_init__(self) -> None:
        # تحقق صارم فشل-مغلق: سجل سيئ الشكل لا يدخل النموذج أبدًا.
        if not isinstance(self.command_id, str) or not _COMMAND_ID_RE.match(self.command_id):
            raise CommandDashboardError("command_id_invalid", str(self.command_id)[:40])
        if not isinstance(self.name, str) or not _NAME_RE.match(self.name) or len(self.name) > MAX_NAME_LENGTH:
            raise CommandDashboardError("name_invalid")
        if not isinstance(self.risk, RiskLevel):
            raise CommandDashboardError("risk_invalid")
        if not isinstance(self.status, CommandStatus):
            raise CommandDashboardError("status_invalid")
        if not isinstance(self.approval, ApprovalState):
            raise CommandDashboardError("approval_invalid")
        for stamp_name in ("submitted_at_ms", "updated_at_ms"):
            value = getattr(self, stamp_name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise CommandDashboardError("timestamp_invalid", stamp_name)
        if self.updated_at_ms < self.submitted_at_ms:
            raise CommandDashboardError("timestamps_order_invalid")
        if self.finished_at_ms is not None:
            if isinstance(self.finished_at_ms, bool) or not isinstance(self.finished_at_ms, int):
                raise CommandDashboardError("timestamp_invalid", "finished_at_ms")
            if self.finished_at_ms < self.submitted_at_ms:
                raise CommandDashboardError("timestamps_order_invalid")
            if self.duration_ms is None or self.duration_ms < 0:
                raise CommandDashboardError("duration_invalid")
        if self.status in _TERMINAL_STATUSES and self.finished_at_ms is None:
            raise CommandDashboardError("terminal_without_finish")
        if not isinstance(self.outcome_note, str) or len(self.outcome_note) > MAX_NOTE_LENGTH:
            raise CommandDashboardError("outcome_note_invalid")
        if self.error_reason is not None and (not isinstance(self.error_reason, str) or not self.error_reason):
            raise CommandDashboardError("error_reason_invalid")

    @property
    def is_terminal(self) -> bool:
        return self.status in _TERMINAL_STATUSES

    @property
    def is_active(self) -> bool:
        return not self.is_terminal


def _coerce_enum(value: Any, enum_cls: type, reason: str):
    if isinstance(value, enum_cls):
        return value
    if isinstance(value, str):
        try:
            return enum_cls(value)
        except ValueError:
            pass
    raise CommandDashboardError(reason, str(value)[:40])


class DashboardModel:
    """سجل أوامر محدود الذاكرة مع انتقالات صارمة وبوابة موافقات.

    السعة: عند الامتلاء تُطرد أقدم سجلات منتهية فقط؛ إن لم توجد سجلات
    منتهية يُرفض التسجيل بفشل مغلق — الأوامر النشطة لا تُطرد أبدًا.
    ليست خيط-الآمان عمدًا (استهلاك مفرد-الخيط في طبقة مركز الأوامر).
    """

    def __init__(self, *, max_records: int = DEFAULT_MAX_RECORDS, clock_ms=None) -> None:
        if isinstance(max_records, bool) or not isinstance(max_records, int) or not 1 <= max_records <= _MAX_RECORDS_LIMIT:
            raise CommandDashboardError("max_records_invalid")
        self._max_records = max_records
        self._clock_ms = clock_ms or (lambda: 0)
        self._records: "dict[str, CommandRecord]" = {}
        self._counter = 0

    # -- تسجيل ------------------------------------------------------------

    def register(
        self,
        name: str,
        risk: RiskLevel | str,
        *,
        approval_required: bool,
        command_id: str | None = None,
        at_ms: int | None = None,
    ) -> CommandRecord:
        """يسجل أمرًا جديدًا في حالة PENDING مع حالة الموافقة الابتدائية."""
        if at_ms is None:
            at_ms = self._clock_ms()
        if isinstance(at_ms, bool) or not isinstance(at_ms, int) or at_ms < 0:
            raise CommandDashboardError("timestamp_invalid", "at_ms")
        if command_id is None:
            self._counter += 1
            command_id = "cmd-{:06d}".format(self._counter)
        if command_id in self._records:
            raise CommandDashboardError("command_id_duplicate", command_id)
        self._ensure_capacity()
        record = CommandRecord(
            command_id=command_id,
            name=name,
            risk=_coerce_enum(risk, RiskLevel, "risk_invalid"),
            status=CommandStatus.PENDING,
            approval=ApprovalState.WAITING if approval_required else ApprovalState.NOT_REQUIRED,
            submitted_at_ms=at_ms,
            updated_at_ms=at_ms,
        )
        self._records[command_id] = record
        return record

    def _ensure_capacity(self) -> None:
        if len(self._records) < self._max_records:
            return
        # طرد أقدم منتهٍ بالترتيب الزمني للتحديث.
        finished = sorted(
            (r for r in self._records.values() if r.is_terminal),
            key=lambda r: (r.updated_at_ms, r.command_id),
        )
        if not finished:
            raise CommandCapacityError("capacity_full_active_only")
        del self._records[finished[0].command_id]

    # -- انتقالات ---------------------------------------------------------

    def transition(
        self,
        command_id: str,
        new_status: CommandStatus | str,
        *,
        at_ms: int | None = None,
        outcome_note: str = "",
        error_reason: str | None = None,
    ) -> CommandRecord:
        """انتقال حالة صارم: يرفض المسارات غير المسموحة والبوابات غير المستوفاة."""
        current = self._get(command_id)
        target = _coerce_enum(new_status, CommandStatus, "status_invalid")
        if at_ms is None:
            at_ms = self._clock_ms()
        if isinstance(at_ms, bool) or not isinstance(at_ms, int) or at_ms < 0:
            raise CommandDashboardError("timestamp_invalid", "at_ms")
        if at_ms < current.submitted_at_ms:
            raise CommandDashboardError("timestamps_order_invalid")
        if target not in _ALLOWED_TRANSITIONS[current.status]:
            raise CommandDashboardError(
                "transition_illegal", "{}->{}".format(current.status.value, target.value)
            )
        # بوابة الموافقة: لا تشغيل قبل منح الموافقة إن كانت مطلوبة.
        if target is CommandStatus.RUNNING and current.approval is ApprovalState.WAITING:
            raise CommandDashboardError("approval_required")
        if target is CommandStatus.RUNNING and current.approval is ApprovalState.DENIED:
            raise CommandDashboardError("approval_denied")

        updates: "dict[str, Any]" = {"status": target, "updated_at_ms": at_ms}
        if target in _TERMINAL_STATUSES:
            if target is CommandStatus.FAILED and not error_reason:
                raise CommandDashboardError("error_reason_required")
            updates["finished_at_ms"] = at_ms
            updates["duration_ms"] = at_ms - current.submitted_at_ms
            if error_reason:
                updates["error_reason"] = error_reason
        if outcome_note:
            updates["outcome_note"] = outcome_note
        updated = replace(current, **updates)
        self._records[command_id] = updated
        return updated

    # -- موافقات ----------------------------------------------------------

    def grant_approval(self, command_id: str, *, at_ms: int | None = None) -> CommandRecord:
        """منح موافقة معلّقة — يرفض إن لم تكن في انتظار."""
        current = self._get(command_id)
        if current.approval is not ApprovalState.WAITING:
            raise CommandDashboardError("approval_state_invalid", current.approval.value)
        if at_ms is None:
            at_ms = self._clock_ms()
        updated = replace(current, approval=ApprovalState.GRANTED, updated_at_ms=at_ms)
        self._records[command_id] = updated
        return updated

    def deny_approval(self, command_id: str, *, at_ms: int | None = None) -> CommandRecord:
        """رفض موافقة معلّقة — يرفض إن لم تكن في انتظار."""
        current = self._get(command_id)
        if current.approval is not ApprovalState.WAITING:
            raise CommandDashboardError("approval_state_invalid", current.approval.value)
        if at_ms is None:
            at_ms = self._clock_ms()
        updated = replace(current, approval=ApprovalState.DENIED, updated_at_ms=at_ms)
        self._records[command_id] = updated
        return updated

    # -- قراءة ------------------------------------------------------------

    def _get(self, command_id: str) -> CommandRecord:
        record = self._records.get(command_id)
        if record is None:
            raise CommandDashboardError("command_unknown", str(command_id)[:40])
        return record

    def get(self, command_id: str) -> CommandRecord:
        return self._get(command_id)

    def query(
        self,
        *,
        status: CommandStatus | str | None = None,
        risk: RiskLevel | str | None = None,
        active_only: bool = False,
    ) -> "tuple[CommandRecord, ...]":
        """استعلام مفلتر مرتب زمنيًا (الأحدث أولًا ثم المعرف استقرارًا)."""
        status_filter = _coerce_enum(status, CommandStatus, "status_invalid") if status is not None else None
        risk_filter = _coerce_enum(risk, RiskLevel, "risk_invalid") if risk is not None else None
        selected = [
            r
            for r in self._records.values()
            if (status_filter is None or r.status is status_filter)
            and (risk_filter is None or r.risk is risk_filter)
            and (not active_only or r.is_active)
        ]
        selected.sort(key=lambda r: (-r.submitted_at_ms, r.command_id))
        return tuple(selected)

    def summary(self) -> "dict[str, Any]":
        """ملخص عدّي حتمي: توزيع الحالات، متوسط/أقصى مدة، عمر أقدم نشط."""
        counts: "dict[str, int]" = {s.value: 0 for s in CommandStatus}
        durations: list[int] = []
        for r in self._records.values():
            counts[r.status.value] += 1
            if r.duration_ms is not None:
                durations.append(r.duration_ms)
        active = [r for r in self._records.values() if r.is_active]
        now = self._clock_ms()
        return {
            "total": len(self._records),
            "active": len(active),
            "counts": counts,
            "finished": len(durations),
            "duration_avg_ms": (sum(durations) / len(durations)) if durations else None,
            "duration_max_ms": max(durations) if durations else None,
            "oldest_active_age_ms": max((now - r.submitted_at_ms for r in active), default=0),
        }

    @property
    def size(self) -> int:
        return len(self._records)


# -- العرض النصي الحتمي ---------------------------------------------------

_STATUS_LABELS_AR: "dict[str, str]" = {
    "PENDING": "قيد-التحضير",
    "AWAITING_APPROVAL": "بانتظار-الموافقة",
    "RUNNING": "قيد-التنفيذ",
    "SUCCEEDED": "نجح",
    "FAILED": "فشل",
    "CANCELLED": "أُلغي",
    "REJECTED": "مرفوض",
}


def render_text(snapshot: Mapping[str, Any]) -> str:
    """عرض نصي عربي حتمي من snapshot النموذج — للسجلات والمعاينات فقط.

    الدالة نقية: نفس المدخلات تعطي نفس النص بايت-ببايت، ولا I/O إطلاقًا.
    """
    if not isinstance(snapshot, Mapping):
        raise CommandDashboardError("snapshot_not_object")
    for key in ("total", "active", "counts", "records"):
        if key not in snapshot:
            raise CommandDashboardError("snapshot_missing_key", key)
    counts = snapshot["counts"]
    if not isinstance(counts, Mapping) or not isinstance(snapshot["records"], (list, tuple)):
        raise CommandDashboardError("snapshot_shape_invalid")

    lines: list[str] = []
    lines.append("لوحة الأوامر — الإجمالي: {} | النشط: {}".format(snapshot["total"], snapshot["active"]))
    finished_counts = {k: v for k, v in counts.items() if k in {s.value for s in _TERMINAL_STATUSES}}
    lines.append(
        "المنتهية: {}".format(
            " | ".join("{}={}".format(_STATUS_LABELS_AR[k], v) for k, v in sorted(finished_counts.items()))
        )
    )
    lines.append("-" * 56)
    records = sorted(snapshot["records"], key=lambda r: str(r.get("command_id", "")))
    for record in records:
        if not isinstance(record, Mapping) or "command_id" not in record or "status" not in record:
            raise CommandDashboardError("record_shape_invalid")
        status_label = _STATUS_LABELS_AR.get(record["status"], str(record["status"]))
        duration = record.get("duration_ms")
        duration_text = "{}ms".format(duration) if duration is not None else "-"
        risk_text = str(record.get("risk", "-")).lower()
        lines.append(
            "[{}] {} | {} | {} | {}".format(
                record["command_id"], str(record.get("name", "-"))[:24], status_label, risk_text, duration_text
            )
        )
    lines.append("-" * 56)
    return "\n".join(lines)

