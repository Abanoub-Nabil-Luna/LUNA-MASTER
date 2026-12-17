"""Run report and cross-run diff for workflow executions (system #18 support).

Complements modules.core.lok_workflow_preview: the preview validates and orders
steps before execution; this module consumes what a runner recorded (لقطات
تشغيل) and produces a single-run report and a deterministic diff between two
runs. لا تنفيذ هنا ولا اتصال بمحرك الأتمتة — طبقة تقارير صرفة.

Design:
- مخطط لقطة صارم: run_id نصي، خطوات بمعرفات فريدة وحالات معروفة؛ الحالة
  النهائية تتطلب ended_ms، والغير نهائية تمنعه، والنهاية لا تسبق البداية؛
- fail-closed: أي خرق مخطط يرفع RunReportError برمز واضح، بلا تقرير جزئي؛
- diff_runs: فروق حتمية (إضافات/حذوف/تغير حالة/إعادة محاولة/مدد) بمعرفات
  مرتبة، وحكم عام improved/regressed/mixed/unchanged بقاعدة صريحة؛
- render_diff: تقرير عربي حتمي.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

# حدود ومعجم صريح.
_MAX_STEPS = 500
_MAX_ID = 120
_MAX_ATTEMPTS = 10

_TERMINAL_STATUSES = ("succeeded", "failed", "skipped")
_ALL_STATUSES = ("queued", "running") + _TERMINAL_STATUSES

_VERDICT_UNCHANGED = "unchanged"
_VERDICT_MIXED = "mixed"
_VERDICT_IMPROVED = "improved"
_VERDICT_REGRESSED = "regressed"


class RunReportError(ValueError):
    """خطأ مخطط لقطة تشغيل: برمز واضح بدل استثناءات غامضة."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _validate_run_schema(run: Any) -> list[str]:
    """يعيد أكواد مخالفات المخطط؛ القائمة الفارغة تعني لقطة سليمة."""
    issues: list[str] = []
    if not isinstance(run, Mapping):
        return ["run_not_object"]
    run_id = run.get("run_id")
    if not isinstance(run_id, str) or not run_id or len(run_id) > _MAX_ID:
        issues.append("run_id_invalid")
    steps = run.get("steps")
    if not isinstance(steps, list):
        issues.append("steps_missing")
        return issues
    if len(steps) > _MAX_STEPS:
        issues.append("too_many_steps")
        return issues
    seen: set[str] = set()
    for step in steps:
        if not isinstance(step, Mapping):
            issues.append("step_not_object")
            continue
        step_id = step.get("step_id")
        if not isinstance(step_id, str) or not step_id or len(step_id) > _MAX_ID:
            issues.append("step_id_invalid")
        elif step_id in seen:
            issues.append("duplicate_step_id")
        else:
            seen.add(step_id)
        status = step.get("status")
        if status not in _ALL_STATUSES:
            issues.append("status_invalid")
        attempts = step.get("attempts", 1)
        if not isinstance(attempts, int) or isinstance(attempts, bool) or attempts < 1 or attempts > _MAX_ATTEMPTS:
            issues.append("attempts_invalid")
        started = step.get("started_ms")
        ended = step.get("ended_ms")
        for name, value in (("started_ms", started), ("ended_ms", ended)):
            if value is not None and (not isinstance(value, int) or isinstance(value, bool) or value < 0):
                issues.append(name + "_invalid")
        if isinstance(started, int) and isinstance(ended, int) and ended < started:
            issues.append("ended_before_started")
        if status in _TERMINAL_STATUSES and ended is None:
            issues.append("terminal_requires_ended_ms")
        if status in ("queued", "running") and ended is not None:
            issues.append("non_terminal_with_ended_ms")
    return issues


@dataclass(frozen=True)
class RunStep:
    """خطوة مُسجّلة: الحالة، المحاولات، والطوابع الزمنية الاختيارية."""

    step_id: str
    status: str
    attempts: int = 1
    started_ms: int | None = None
    ended_ms: int | None = None

    @property
    def duration_ms(self) -> int | None:
        if self.started_ms is None or self.ended_ms is None:
            return None
        return self.ended_ms - self.started_ms


@dataclass(frozen=True)
class RunSnapshot:
    """لقطة تشغيل متحقق منها: بلا أي مخالفة مخطط."""

    run_id: str
    steps: tuple[RunStep, ...]

    def step_map(self) -> dict[str, RunStep]:
        return {step.step_id: step for step in self.steps}


def build_run(run: Mapping[str, Any]) -> RunSnapshot:
    """يبني لقطة متحقق منها أو يرفع RunReportError بأول مخالفة."""
    issues = _validate_run_schema(run)
    if issues:
        raise RunReportError(issues[0], "لقطة التشغيل تخالف المخطط: " + issues[0])
    steps = tuple(
        RunStep(
            step_id=step["step_id"],
            status=step["status"],
            attempts=step.get("attempts", 1),
            started_ms=step.get("started_ms"),
            ended_ms=step.get("ended_ms"),
        )
        for step in run["steps"]
    )
    return RunSnapshot(run_id=run["run_id"], steps=steps)


def run_report(run: Mapping[str, Any]) -> dict[str, Any]:
    """تقرير تشغيل واحد: إجماليات الحالات، المدى الكلي، وأبطأ خطوة."""
    snapshot = build_run(run)
    totals: dict[str, int] = {status: 0 for status in _ALL_STATUSES}
    for step in snapshot.steps:
        totals[step.status] += 1
    durations = [(step.step_id, step.duration_ms) for step in snapshot.steps if step.duration_ms is not None]
    total_duration = sum(duration for _step_id, duration in durations)
    slowest = max(durations, key=lambda item: (item[1], item[0])) if durations else None
    failed = tuple(step.step_id for step in snapshot.steps if step.status == "failed")
    return {
        "run_id": snapshot.run_id,
        "totals": totals,
        "total_duration_ms": total_duration,
        "slowest": {"step_id": slowest[0], "duration_ms": slowest[1]} if slowest else None,
        "failed_steps": failed,
    }


@dataclass(frozen=True)
class RunDiff:
    """فرق حتمي بين تشغيلين: قوائم مرتبة بالمعرف وحكم عام صريح."""

    steps_added: tuple[str, ...]
    steps_removed: tuple[str, ...]
    status_changes: tuple[tuple[str, str, str], ...]
    retry_increases: tuple[tuple[str, int, int], ...]
    duration_deltas_ms: tuple[tuple[str, int], ...]
    verdict: str


def diff_runs(previous: Mapping[str, Any], current: Mapping[str, Any]) -> RunDiff:
    """يقارن لقطتين ويعيد فروقًا مرتبة حتميًا مع حكم عام بقاعدة صريحة."""
    old = build_run(previous)
    new = build_run(current)
    old_map = old.step_map()
    new_map = new.step_map()
    added = tuple(sorted(set(new_map) - set(old_map)))
    removed = tuple(sorted(set(old_map) - set(new_map)))
    common = sorted(set(old_map) & set(new_map))
    status_changes: list[tuple[str, str, str]] = []
    retry_increases: list[tuple[str, int, int]] = []
    duration_deltas: list[tuple[str, int]] = []
    for step_id in common:
        old_step = old_map[step_id]
        new_step = new_map[step_id]
        if old_step.status != new_step.status:
            status_changes.append((step_id, old_step.status, new_step.status))
        if new_step.attempts > old_step.attempts:
            retry_increases.append((step_id, old_step.attempts, new_step.attempts))
        old_duration = old_step.duration_ms
        new_duration = new_step.duration_ms
        if old_duration is not None and new_duration is not None:
            delta = new_duration - old_duration
            if delta != 0:
                duration_deltas.append((step_id, delta))
    old_failed = len([s for s in old_map.values() if s.status == "failed"])
    new_failed = len([s for s in new_map.values() if s.status == "failed"])
    regressed = any(new_status == "failed" for _s, _o, new_status in status_changes) or new_failed > old_failed
    improved = (not regressed) and (
        any(old_status == "failed" for _s, old_status, _n in status_changes) or new_failed < old_failed
    )
    if regressed:
        verdict = _VERDICT_REGRESSED
    elif improved:
        verdict = _VERDICT_IMPROVED
    elif status_changes or retry_increases or duration_deltas or added or removed:
        verdict = _VERDICT_MIXED
    else:
        verdict = _VERDICT_UNCHANGED
    return RunDiff(
        steps_added=added,
        steps_removed=removed,
        status_changes=tuple(status_changes),
        retry_increases=tuple(retry_increases),
        duration_deltas_ms=tuple(sorted(duration_deltas, key=lambda item: (item[1], item[0]))),
        verdict=verdict,
    )


def render_diff(diff: RunDiff) -> str:
    """يرندر الفرق عربيًا بشكل حتمي."""
    if not isinstance(diff, RunDiff):
        raise RunReportError("diff_invalid", "المُرندَر يجب أن يكون RunDiff")
    verdict_ar = {
        _VERDICT_UNCHANGED: "بلا تغيير",
        _VERDICT_MIXED: "متغيّر",
        _VERDICT_IMPROVED: "تحسّن",
        _VERDICT_REGRESSED: "تراجع",
    }[diff.verdict]
    lines = [
        "فرق التشغيلين — الحكم: " + verdict_ar
        + " | أضيف: " + str(len(diff.steps_added))
        + " | حُذف: " + str(len(diff.steps_removed))
        + " | تغيّرت حالته: " + str(len(diff.status_changes))
    ]
    for step_id in diff.steps_added:
        lines.append("+ " + step_id)
    for step_id in diff.steps_removed:
        lines.append("- " + step_id)
    for step_id, old_status, new_status in diff.status_changes:
        lines.append("~ " + step_id + ": " + old_status + " ← " + new_status)
    for step_id, old_attempts, new_attempts in diff.retry_increases:
        lines.append("! " + step_id + ": محاولات " + str(old_attempts) + " ← " + str(new_attempts))
    return "\n".join(lines)


__all__ = [
    "RunReportError",
    "RunStep",
    "RunSnapshot",
    "build_run",
    "run_report",
    "RunDiff",
    "diff_runs",
    "render_diff",
]
