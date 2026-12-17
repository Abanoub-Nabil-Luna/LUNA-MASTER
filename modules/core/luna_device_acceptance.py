"""Device-acceptance evidence model (pure layer for the 60-system audit).

Many systems in LOKY_SYSTEMS_60_AUDIT_AR.json stay "implemented_needs_device_test"
until a human runs real Windows checks. scripts/device_acceptance_60.py produces
raw JSON reports; this module adds the missing structured evidence layer on top:

- AcceptanceCheck: one validated check outcome, digest-pinned (sha256 of the
  evidence output) — a PASSED check without a digest is rejected (honesty).
- AcceptanceSession: bounded per-machine collection with a required-checklist;
  verdict computation with freshness, and fail-closed merge (conflicting
  digests for the same check refuse to merge instead of silently overwriting).
- AcceptanceVerdict + render_acceptance_report(): deterministic Arabic output.

No I/O and no process execution here: evidence is passed in by the caller
(script, notebook, or future runner), keeping this layer testable in CI.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from enum import Enum
from typing import Any, Iterable, Mapping

__all__ = [
    "DEFAULT_MAX_AGE_DAYS",
    "MAX_CHECKS",
    "MAX_DETAIL_LENGTH",
    "AcceptanceCheck",
    "AcceptanceSession",
    "AcceptanceStatus",
    "AcceptanceVerdict",
    "SessionError",
    "VerdictError",
    "render_acceptance_report",
]

DEFAULT_MAX_AGE_DAYS = 30
MAX_CHECKS = 1_000
MAX_DETAIL_LENGTH = 300
_MAX_SYSTEM_NUMBER = 60

_SYSTEM_RE = re.compile(r"^[0-9]{1,2}$")
_CHECK_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,63}$")
_TAG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,63}$")
_DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")


class SessionError(ValueError):
    """خطأ في جلسة قبول الجهاز مع رمز سبب قابل للفحص."""

    def __init__(self, reason: str, detail: str = "") -> None:
        super().__init__(f"{reason}" + (f": {detail}" if detail else ""))
        self.reason = reason


VerdictError = SessionError


class AcceptanceStatus(str, Enum):
    """حالة فحص واحد — المتخطى موثق لكنه ليس نجاحًا (فلسفة السكربت نفسها)."""

    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"


def _check_ms(value: Any, reason: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 2 ** 53:
        raise SessionError(reason)
    return value


@dataclass(frozen=True)
class AcceptanceCheck:
    """فحص واحد موثق: نظام، اسم، حالة، بصمة دليل، طابع زمني، وسم جهاز."""

    system_number: int
    check_name: str
    status: AcceptanceStatus
    ran_at_ms: int
    machine_tag: str
    output_digest: "str | None" = None
    detail: str = ""

    def __post_init__(self) -> None:
        if isinstance(self.system_number, bool) or not isinstance(self.system_number, int) or not 1 <= self.system_number <= _MAX_SYSTEM_NUMBER:
            raise SessionError("system_number_invalid")
        if not isinstance(self.check_name, str) or not _CHECK_NAME_RE.match(self.check_name):
            raise SessionError("check_name_invalid", str(self.check_name)[:40])
        if not isinstance(self.status, AcceptanceStatus):
            if isinstance(self.status, str) and self.status in {s.value for s in AcceptanceStatus}:
                raise SessionError("status_not_enum", str(self.status))
            raise SessionError("status_invalid")
        _check_ms(self.ran_at_ms, "timestamp_invalid")
        if not isinstance(self.machine_tag, str) or not _TAG_RE.match(self.machine_tag):
            raise SessionError("machine_tag_invalid", str(self.machine_tag)[:40])
        if not isinstance(self.detail, str) or len(self.detail) > MAX_DETAIL_LENGTH:
            raise SessionError("detail_invalid")
        # الصدق الإلزامي: نجاح بلا بصمة دليل = رفض.
        if self.output_digest is not None and (not isinstance(self.output_digest, str) or not _DIGEST_RE.match(self.output_digest)):
            raise SessionError("digest_invalid")
        if self.status is AcceptanceStatus.PASSED and not self.output_digest:
            raise SessionError("passed_requires_digest")
        if self.status is AcceptanceStatus.SKIPPED and not self.detail:
            # المتخطى يجب أن يوثق سببه صراحةً.
            raise SessionError("skipped_requires_detail")
        if self.status is AcceptanceStatus.FAILED and not self.detail:
            raise SessionError("failed_requires_detail")

    @property
    def key(self) -> "tuple[int, str]":
        return (self.system_number, self.check_name)


@dataclass(frozen=True)
class AcceptanceVerdict:
    """حكم الجلسة: passed فقط عند اكتمال القائمة المطلوبة بنضارة سارية."""

    status: str                       # passed | failed | incomplete | stale
    reasons: "tuple[str, ...]" = ()
    failing: "tuple[str, ...]" = ()
    skipped: "tuple[str, ...]" = ()
    stale: "tuple[str, ...]" = ()


@dataclass(frozen=True)
class _RequiredItem:
    system_number: int
    check_name: str


class AcceptanceSession:
    """جلسة قبول لجهاز واحد: قائمة مطلوبة + فحوص مسجلة + حكم محسوب.

    القائمة المطلوبة تعرّف ما يكفي للنجاح؛ الفحص خارج نطاق القائمة يُرفض
    (فشل مغلق) بدل تجميع أدلة بلا معنى. ليست خيط-الآمان عمدًا.
    """

    def __init__(
        self,
        *,
        machine_tag: str,
        required: "Iterable[tuple[int, str]]",
        clock_ms=None,
        max_age_days: int = DEFAULT_MAX_AGE_DAYS,
    ) -> None:
        if not isinstance(machine_tag, str) or not _TAG_RE.match(machine_tag):
            raise SessionError("machine_tag_invalid", str(machine_tag)[:40])
        if isinstance(max_age_days, bool) or not isinstance(max_age_days, int) or not 1 <= max_age_days <= 3_650:
            raise SessionError("max_age_invalid")
        required_items: "list[_RequiredItem]" = []
        seen: "set[tuple[int, str]]" = set()
        for item in required:
            if not isinstance(item, tuple) or len(item) != 2:
                raise SessionError("required_item_invalid", str(item)[:40])
            system_number, check_name = item
            if isinstance(system_number, bool) or not isinstance(system_number, int) or not 1 <= system_number <= _MAX_SYSTEM_NUMBER:
                raise SessionError("system_number_invalid")
            if not isinstance(check_name, str) or not _CHECK_NAME_RE.match(check_name):
                raise SessionError("check_name_invalid", str(check_name)[:40])
            key = (system_number, check_name)
            if key in seen:
                raise SessionError("required_duplicate", "{}#{}".format(system_number, check_name))
            seen.add(key)
            required_items.append(_RequiredItem(system_number=system_number, check_name=check_name))
        if not required_items:
            raise SessionError("required_empty")
        self._machine_tag = machine_tag
        self._required = tuple(required_items)
        self._max_age_days = max_age_days
        self._clock_ms = clock_ms or (lambda: 0)
        self._checks: "dict[tuple[int, str], AcceptanceCheck]" = {}

    # -- تسجيل ------------------------------------------------------------

    def add_check(self, check: AcceptanceCheck) -> AcceptanceCheck:
        """تسجيل فحص: نفس النظام يجب، ووسم الجهاز مطابق، والتكرار مرفوض."""
        if not isinstance(check, AcceptanceCheck):
            raise SessionError("check_not_object")
        if check.machine_tag != self._machine_tag:
            raise SessionError("machine_tag_mismatch", check.machine_tag)
        if check.key not in {(i.system_number, i.check_name) for i in self._required}:
            raise SessionError("check_out_of_scope", "{}#{}".format(check.system_number, check.check_name))
        if check.key in self._checks:
            raise SessionError("check_duplicate", "{}#{}".format(check.system_number, check.check_name))
        if len(self._checks) >= MAX_CHECKS:
            raise SessionError("capacity_full")
        self._checks[check.key] = check
        return check

    # -- حكم --------------------------------------------------------------

    def verdict(self, *, now_ms: "int | None" = None) -> AcceptanceVerdict:
        """الحكم: نضارة بالساعة المحقونة، والمتخطى يمنع النجاح دون إخفاق."""
        if now_ms is None:
            now_ms = self._clock_ms()
        _check_ms(now_ms, "timestamp_invalid")
        cutoff = now_ms - self._max_age_days * 24 * 3600 * 1_000

        failing: "list[str]" = []
        skipped: "list[str]" = []
        stale: "list[str]" = []
        missing: "list[str]" = []

        for item in self._required:
            label = "{}#{}".format(item.system_number, item.check_name)
            check = self._checks.get(item.key)
            if check is None:
                missing.append(label)
                continue
            if check.status is AcceptanceStatus.FAILED:
                failing.append(label)
            elif check.status is AcceptanceStatus.SKIPPED:
                skipped.append(label)
            elif check.ran_at_ms < cutoff:
                stale.append(label)

        reasons: "list[str]" = []
        if failing:
            reasons.append("has_failures")
        if missing:
            reasons.append("missing_checks")
        if stale:
            reasons.append("stale_checks")
        if skipped:
            reasons.append("skipped_present")
        if not reasons:
            reasons.append("ok")
            return AcceptanceVerdict(status="passed", reasons=("ok",))
        if failing:
            status = "failed"
        elif missing or stale:
            status = "incomplete"
        else:
            # متخطى فقط: موثق لكنه ليس نجاحًا ولا إخفاقًا.
            status = "incomplete"
        return AcceptanceVerdict(
            status=status,
            reasons=tuple(reasons),
            failing=tuple(sorted(failing)),
            skipped=tuple(sorted(skipped)),
            stale=tuple(sorted(stale)),
        )

    # -- دمج وتقرير --------------------------------------------------------

    def conflicts_with(self, other: "AcceptanceSession") -> "tuple[tuple[int, str], ...]":
        """مفاتيح الفحوص المتضاربة (نفس المفتاح، بصمتان مختلفتان، كلاهما ناجح)."""
        if not isinstance(other, AcceptanceSession):
            raise SessionError("session_not_object")
        conflicts: "list[tuple[int, str]]" = []
        for key, mine in self._checks.items():
            theirs = other._checks.get(key)
            if theirs is None:
                continue
            if mine.status is AcceptanceStatus.PASSED and theirs.status is AcceptanceStatus.PASSED:
                if mine.output_digest != theirs.output_digest:
                    conflicts.append(key)
        return tuple(sorted(conflicts))

    def merge(self, other: "AcceptanceSession") -> "AcceptanceSession":
        """دمج فشل-مغلق: جهاز واحد فقط، وبلا أي تعارض بصمات."""
        if other.machine_tag != self.machine_tag:
            raise SessionError("machine_tag_mismatch", other.machine_tag)
        conflicts = self.conflicts_with(other)
        if conflicts:
            raise SessionError("merge_conflict", ",".join("{}#{}".format(s, c) for s, c in conflicts)[:120])
        merged = AcceptanceSession(
            machine_tag=self._machine_tag,
            required=[(i.system_number, i.check_name) for i in self._required],
            clock_ms=self._clock_ms,
            max_age_days=self._max_age_days,
        )
        for check in list(self._checks.values()) + list(other._checks.values()):
            # الفحص الموجود يبقى (الأول يفوز) — لا تعارضات بعد الفحص أعلاه.
            if check.key not in merged._checks:
                merged.add_check(check)
        return merged

    def report(self) -> "dict[str, Any]":
        """تقرير حتمي قابل للتسلسل JSON — مدخل العرض النصي."""
        verdict = self.verdict()
        by_status: "dict[str, int]" = {s.value: 0 for s in AcceptanceStatus}
        checks_out: "list[dict[str, Any]]" = []
        for check in sorted(self._checks.values(), key=lambda c: (c.system_number, c.check_name)):
            by_status[check.status.value] += 1
            checks_out.append(
                {
                    "system_number": check.system_number,
                    "check_name": check.check_name,
                    "status": check.status.value,
                    "ran_at_ms": check.ran_at_ms,
                    "output_digest": check.output_digest,
                    "detail": check.detail,
                }
            )
        return {
            "machine_tag": self._machine_tag,
            "required_total": len(self._required),
            "recorded": len(self._checks),
            "by_status": by_status,
            "verdict": verdict.status,
            "verdict_reasons": list(verdict.reasons),
            "checks": checks_out,
        }

    # -- قراءة -------------------------------------------------------------

    @property
    def machine_tag(self) -> str:
        return self._machine_tag

    @property
    def size(self) -> int:
        return len(self._checks)

    def get(self, system_number: int, check_name: str) -> AcceptanceCheck:
        check = self._checks.get((system_number, check_name))
        if check is None:
            raise SessionError("check_unknown", "{}#{}".format(system_number, check_name))
        return check


# -- العرض النصي الحتمي ---------------------------------------------------

_STATUS_AR: "dict[str, str]" = {
    "passed": "نجح",
    "failed": "فشل",
    "skipped": "تخطي-موثق",
}
_VERDICT_AR: "dict[str, str]" = {
    "passed": "مقبول",
    "failed": "مرفوض",
    "incomplete": "غير-مكتمل",
    "stale": "منتهي-النضارة",
}


def render_acceptance_report(report: Mapping[str, Any]) -> str:
    """عرض نصي عربي حتمي لتقرير القبول — نقية بلا أي I/O."""
    if not isinstance(report, Mapping):
        raise SessionError("report_not_object")
    for key in ("machine_tag", "verdict", "checks"):
        if key not in report:
            raise SessionError("report_missing_key", key)
    checks = report["checks"]
    if not isinstance(checks, (list, tuple)):
        raise SessionError("report_shape_invalid")
    verdict_label = _VERDICT_AR.get(str(report["verdict"]), str(report["verdict"]))
    lines: "list[str]" = [
        "قبول الجهاز: {} — الحكم: {}".format(report["machine_tag"], verdict_label),
        "الفحوص المسجلة: {}".format(len(checks)),
    ]
    for item in sorted(checks, key=lambda c: (c.get("system_number", 0), str(c.get("check_name", "")))):
        if not isinstance(item, Mapping) or "system_number" not in item or "status" not in item:
            raise SessionError("report_record_invalid")
        status_label = _STATUS_AR.get(str(item["status"]), str(item["status"]))
        digest = item.get("output_digest")
        digest_text = str(digest)[:12] if digest else "-"
        lines.append(
            "#{}/{} {} [{}]".format(
                item["system_number"], str(item.get("check_name", "-")), status_label, digest_text
            )
        )
    return "\n".join(lines)

