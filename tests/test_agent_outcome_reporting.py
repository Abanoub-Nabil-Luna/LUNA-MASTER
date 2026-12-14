# -*- coding: utf-8 -*-
"""اختبارات وصول نتيجة حلقة التحقق إلى سجل مهام الوكيل — بما نجح وما فشل.

بند 3-د (الإبلاغ): أخطاء التنفيذ التي رصّتها حلقة الوكيل يجب أن تصل إلى
سبب فشل المهمة في دورة الحياة (يظهر في تفاصيل المهمة) دون أي محتوى حساس،
مع بقاء العقمة في fail() هي خط الدفاع الوحيد عن التنسيق.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
for p in (str(ROOT), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)

from agent_task_lifecycle import (  # noqa: E402
    AgentTaskLifecycle,
    compose_computer_agent_fail_reason,
)


def test_outcome_with_errors_composes_count_and_last_type():
    outcome = {"status": "failed", "steps": 6, "screen_evidence": False,
               "exec_errors": 4, "last_error_type": "OSError"}
    assert compose_computer_agent_fail_reason(outcome) == "ComputerAgentIncomplete.x4.OSError"


def test_outcome_without_errors_keeps_the_original_reason():
    assert compose_computer_agent_fail_reason(
        {"status": "failed", "steps": 2}) == "ComputerAgentIncomplete"
    assert compose_computer_agent_fail_reason(
        {"exec_errors": 0, "last_error_type": "OSError"}) == "ComputerAgentIncomplete"


def test_missing_or_broken_outcome_has_its_own_reason():
    assert compose_computer_agent_fail_reason(None) == "ComputerAgentOutcomeMissing"
    assert compose_computer_agent_fail_reason("نص غريب") == "ComputerAgentOutcomeMissing"
    assert compose_computer_agent_fail_reason(
        {"exec_errors": "not-a-number"}) == "ComputerAgentIncomplete"


def test_reason_survives_the_fail_sanitizer(tmp_path):
    lifecycle = AgentTaskLifecycle(store_path=tmp_path / "lifecycle.sqlite3")
    try:
        task_id = lifecycle.begin("computer")
        outcome = {"status": "failed", "exec_errors": 4, "last_error_type": "OSError"}
        assert lifecycle.fail(task_id, compose_computer_agent_fail_reason(outcome)) is True
        events = lifecycle.events(task_id)
        assert events and events[-1]["event"] == "task.failed"
        assert events[-1]["state"]["error_type"] == "ComputerAgentIncomplete.x4.OSError"
    finally:
        lifecycle.close()


def test_main_wires_the_composer_into_the_outcome_path():
    main_source = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "from agent_task_lifecycle import AgentTaskLifecycle, compose_computer_agent_fail_reason" in main_source
    assert "AGENT_TASK_LIFECYCLE.fail(lifecycle_id, compose_computer_agent_fail_reason(outcome))" in main_source
