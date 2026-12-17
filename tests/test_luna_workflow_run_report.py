"""اختبارات تقارير تشغيل سير العمل: مخطط صارم، تقرير، وفرق حتمي."""

import pytest

from modules.core.luna_workflow_run_report import (
    RunDiff,
    RunReportError,
    build_run,
    diff_runs,
    render_diff,
    run_report,
)


def _step(step_id="s1", status="succeeded", **overrides):
    base = {"step_id": step_id, "status": status, "attempts": 1,
            "started_ms": 100, "ended_ms": 260}
    base.update(overrides)
    return base


def _run(run_id="r1", steps=None):
    return {"run_id": run_id, "steps": steps if steps is not None else [_step()]}


# -- المخطط -------------------------------------------------------------------

def test_minimal_run_builds():
    snapshot = build_run(_run())
    assert snapshot.run_id == "r1"
    assert snapshot.steps[0].duration_ms == 160


def test_schema_issue_codes_surface_as_errors():
    cases = [
        ("nope", "run_not_object"),
        ({"steps": []}, "run_id_invalid"),
        (_run(steps="x"), "steps_missing"),
        (_run(steps=[_step(step_id="a"), _step(step_id="a")]), "duplicate_step_id"),
        (_run(steps=[_step(status="exploded")]), "status_invalid"),
        (_run(steps=[_step(attempts=0)]), "attempts_invalid"),
        (_run(steps=[_step(status="failed", ended_ms=None)]), "terminal_requires_ended_ms"),
        (_run(steps=[_step(status="running", ended_ms=500)]), "non_terminal_with_ended_ms"),
        (_run(steps=[_step(started_ms=300, ended_ms=100)]), "ended_before_started"),
    ]
    for run, expected_code in cases:
        with pytest.raises(RunReportError) as err:
            build_run(run)
        assert err.value.code == expected_code


def test_too_many_steps_rejected():
    steps = [_step(step_id="s{}".format(index)) for index in range(501)]
    with pytest.raises(RunReportError) as err:
        build_run(_run(steps=steps))
    assert err.value.code == "too_many_steps"


# -- تقرير التشغيل ------------------------------------------------------------

def test_run_report_totals_and_slowest():
    report = run_report(_run(steps=[
        _step(step_id="a", started_ms=0, ended_ms=50),
        _step(step_id="b", status="failed", attempts=2, started_ms=60, ended_ms=200),
        _step(step_id="c", status="skipped", started_ms=None, ended_ms=None),
    ]))
    assert report["totals"]["succeeded"] == 1
    assert report["totals"]["failed"] == 1
    assert report["totals"]["skipped"] == 1
    assert report["total_duration_ms"] == 190
    assert report["slowest"] == {"step_id": "b", "duration_ms": 140}
    assert report["failed_steps"] == ("b",)


def test_run_report_without_timestamps_has_no_slowest():
    report = run_report(_run(steps=[_step(started_ms=None, ended_ms=None)]))
    assert report["slowest"] is None
    assert report["total_duration_ms"] == 0


# -- الفرق بين تشغيلين --------------------------------------------------------

def test_diff_added_removed_and_status_changes():
    old = _run(steps=[
        _step(step_id="keep", started_ms=0, ended_ms=100),
        _step(step_id="drop", started_ms=0, ended_ms=10),
    ])
    new = _run(steps=[
        _step(step_id="keep", started_ms=0, ended_ms=80),
        _step(step_id="fresh", status="running", started_ms=5, ended_ms=None),
    ])
    diff = diff_runs(old, new)
    assert diff.steps_removed == ("drop",)
    assert diff.steps_added == ("fresh",)
    assert diff.duration_deltas_ms == (("keep", -20),)
    assert diff.verdict == "mixed"


def test_diff_verdict_regressed_on_success_to_failure():
    old = _run(steps=[_step(step_id="a", status="succeeded")])
    new = _run(steps=[_step(step_id="a", status="failed")])
    diff = diff_runs(old, new)
    assert diff.verdict == "regressed"
    assert diff.status_changes == (("a", "succeeded", "failed"),)


def test_diff_verdict_improved_on_failure_to_success():
    old = _run(steps=[_step(step_id="a", status="failed", attempts=3)])
    new = _run(steps=[_step(step_id="a", status="succeeded", attempts=4)])
    diff = diff_runs(old, new)
    assert diff.verdict == "improved"
    assert diff.retry_increases == (("a", 3, 4),)


def test_diff_verdict_unchanged_when_identical():
    diff = diff_runs(_run(), _run(run_id="r2"))
    assert diff.verdict == "unchanged"
    assert diff.steps_added == () and diff.steps_removed == ()


def test_diff_raises_on_invalid_snapshot():
    with pytest.raises(RunReportError):
        diff_runs(_run(), {"run_id": "x"})


# -- العرض الحتمي -------------------------------------------------------------

def test_render_diff_deterministic_arabic():
    old = _run(steps=[_step(step_id="a", status="succeeded"), _step(step_id="gone")])
    new = _run(steps=[_step(step_id="a", status="failed"), _step(step_id="added", status="queued", started_ms=None, ended_ms=None)])
    diff = diff_runs(old, new)
    once = render_diff(diff)
    twice = render_diff(diff)
    assert once == twice
    assert once.startswith("فرق التشغيلين — الحكم: تراجع")
    assert "+ added" in once and "- gone" in once
    assert "~ a: succeeded ← failed" in once
    with pytest.raises(RunReportError):
        render_diff("nope")  # type: ignore[arg-type]
