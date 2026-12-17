"""اختبارات نواة سير العمل (النظام 18): التحقق المغلق، الدورات، والمعاينة الآمنة."""

import pytest

from modules.core.lok_workflow_preview import (
    STEP_CATALOG,
    WorkflowConfig,
    preview_workflow,
    validate_workflow,
)


def _step(step_id, step_type, params=None, nxt=None):
    step = {"id": step_id, "type": step_type}
    if params is not None:
        step["params"] = params
    if nxt is not None:
        step["next"] = nxt
    return step


def _workflow():
    return {
        "name": "nightly.report",
        "steps": [
            _step("s1", "file_read", {"path": "data/x.csv"}, nxt=["s2"]),
            _step("s2", "file_write", {"path": "out/x.txt", "content": "hello"}, nxt=["s3"]),
            _step("s3", "notify", {"title": "تم", "body": "انتهى"}),
        ],
    }


def test_valid_workflow_passes_with_topological_order():
    check = validate_workflow(_workflow())
    assert check.allowed is True
    assert check.order == ("s1", "s2", "s3")
    assert check.overall_risk == "write"


def test_preview_lines_follow_order_and_mark_preview_only():
    preview = preview_workflow(_workflow())
    assert preview["allowed"] is True
    assert len(preview["lines"]) == 3
    assert preview["lines"][0].startswith("1. [read] file_read (s1)")
    assert "preview_only_no_execution" in preview["warnings"]


def test_cycle_is_denied():
    steps = [
        _step("a", "delay", {"seconds": 1}, nxt=["b"]),
        _step("b", "delay", {"seconds": 1}, nxt=["a"]),
    ]
    check = validate_workflow({"name": "loop", "steps": steps})
    assert check.allowed is False
    assert "cycle_detected" in check.reasons


def test_self_loop_is_denied():
    steps = [_step("a", "delay", {"seconds": 1}, nxt=["a"])]
    check = validate_workflow({"name": "self", "steps": steps})
    assert check.allowed is False
    assert "cycle_detected" in check.reasons


def test_dangling_next_is_denied():
    steps = [_step("a", "delay", {"seconds": 1}, nxt=["ghost"])]
    check = validate_workflow({"name": "dangle", "steps": steps})
    assert check.allowed is False
    assert "dangling_next:a:ghost" in check.reasons


def test_duplicate_step_id_is_denied():
    steps = [_step("a", "delay", {"seconds": 1}), _step("a", "delay", {"seconds": 2})]
    check = validate_workflow({"name": "dup", "steps": steps})
    assert check.allowed is False
    assert "duplicate_step_id:a" in check.reasons


def test_unknown_type_and_unknown_param_are_denied():
    check = validate_workflow({"name": "u1", "steps": [_step("a", "teleport", {})]})
    assert check.allowed is False
    assert "unknown_step_type:a" in check.reasons

    steps = [_step("a", "delay", {"seconds": 1, "magic": True})]
    check = validate_workflow({"name": "u2", "steps": steps})
    assert check.allowed is False
    assert "unknown_param:a:magic" in check.reasons


def test_missing_and_mistyped_params_are_denied():
    check = validate_workflow({"name": "m1", "steps": [_step("a", "delay", {})]})
    assert check.allowed is False
    assert "missing_param:a:seconds" in check.reasons

    steps = [_step("a", "delay", {"seconds": "soon"})]
    check = validate_workflow({"name": "m2", "steps": steps})
    assert check.allowed is False
    assert "bad_param_type:a:seconds" in check.reasons

    steps = [_step("a", "file_read", {"path": 42})]
    check = validate_workflow({"name": "m3", "steps": steps})
    assert check.allowed is False
    assert "bad_param_type:a:path" in check.reasons


def test_disconnected_parallel_chains_are_valid_and_previewed():
    """سلسلتان متوازيتان بلا دورات: كلاهما جذور وكل الخطوات تظهر في المعاينة."""
    steps = [
        _step("a1", "delay", {"seconds": 1}, nxt=["a2"]),
        _step("a2", "delay", {"seconds": 1}),
        _step("b1", "delay", {"seconds": 1}, nxt=["b2"]),
        _step("b2", "delay", {"seconds": 1}),
    ]
    check = validate_workflow({"name": "parallel", "steps": steps})
    assert check.allowed is True
    assert set(check.order) == {"a1", "a2", "b1", "b2"}
    preview = preview_workflow({"name": "parallel", "steps": steps})
    assert len(preview["lines"]) == 4


def test_risk_policy_blocks_critical_when_configured():
    steps = [_step("a", "run_command", {"command": "dir"})]
    check = validate_workflow({"name": "risk", "steps": steps}, WorkflowConfig(max_risk="network"))
    assert check.allowed is False
    assert check.reasons == ("risk_above_policy:critical",)


def test_step_count_bound_is_enforced():
    steps = [
        _step("s" + str(i), "delay", {"seconds": 1}, nxt=(["s" + str(i + 1)] if i < 70 else []))
        for i in range(71)
    ]
    check = validate_workflow({"name": "big", "steps": steps}, WorkflowConfig(max_steps=64))
    assert check.allowed is False
    assert "too_many_steps" in check.reasons


def test_preview_redacts_secret_looking_values():
    token = "sk-" + "a" * 28
    steps = [_step("a", "http_fetch", {"url": "https://api.example.com/?key=" + token, "method": "GET"})]
    preview = preview_workflow({"name": "redact", "steps": steps})
    assert preview["allowed"] is True
    assert token not in preview["lines"][0]
    assert "<redacted>" in preview["lines"][0]


def test_step_catalog_risks_are_known_classes():
    for step_type, spec in STEP_CATALOG.items():
        assert spec["risk"] in {"read", "write", "network", "critical"}, step_type


def test_non_object_workflow_is_denied():
    assert validate_workflow("nope").reasons == ("workflow_not_object",)
    assert validate_workflow({"name": "x", "steps": "nope"}).reasons == ("steps_not_list",)
    bad_preview = preview_workflow({"name": "x", "steps": "nope"})
    assert bad_preview["allowed"] is False
    assert bad_preview["lines"] == []

