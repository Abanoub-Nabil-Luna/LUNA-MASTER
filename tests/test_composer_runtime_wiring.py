from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MAIN_SOURCE = (ROOT / "main.py").read_text(encoding="utf-8")


def _send_message_source() -> str:
    start = MAIN_SOURCE.index("def send_message():")
    tail = MAIN_SOURCE[start + len("def send_message():"):]
    next_function = tail.find("\ndef ")
    return tail if next_function < 0 else tail[:next_function]


def test_team_choice_is_consumed_before_early_dispatch_returns():
    source = _send_message_source()
    consume = source.index("COMPOSER_CHIP_STATE.consume_team_request()")
    reset_button = source.index("_team_button.setChecked(False)")
    first_focus_return = source.index("if mode_decision.focus_action == 'start':")
    assert consume < first_focus_return
    assert reset_button < first_focus_return


def test_team_chip_takes_priority_over_automatic_single_agent_routing():
    source = _send_message_source()
    team_guard = source.index(
        "if not _team_requested and (should_route_to_agent("
    )
    team_dispatch = source.index("if _team_requested and message.strip():")
    assert team_guard < team_dispatch


def test_disabling_memory_chip_gates_both_context_retrievers():
    source = _send_message_source()
    start = source.index("_memory_auto_consent = bool(")
    end = source.index("if memory_context:", start)
    memory_block = source[start:end]
    assert "if _chip_memory_on:" in memory_block
    assert memory_block.index("if _chip_memory_on:") < memory_block.index("HUB.context_for(")
    assert memory_block.index("if _chip_memory_on:") < memory_block.index("MEMORY_PLUS.context_block(")


def test_memory_panel_receives_actual_retrieved_context_not_an_empty_placeholder():
    source = _send_message_source()
    assert "_memory_rows = ([{'text': memory_context" in source
    assert "COMPOSER_CHIP_STATE.build_memory_payload(" in source
    assert "update_memory_panel(" in source
    assert "build_memory_payload([], enabled=bool(checked))" not in MAIN_SOURCE


def test_team_panel_refreshes_from_runtime_status_while_running():
    assert "def _refresh_team_runtime_panel(team_id: str)" in MAIN_SOURCE
    assert "TEAM_RUNTIME.status(str(team_id))" in MAIN_SOURCE
    assert "QTimer.singleShot(" in MAIN_SOURCE
    assert "poll_attempt < 180" in MAIN_SOURCE
    assert "'draft', 'running', 'awaiting_review'" in MAIN_SOURCE


def test_memory_choice_is_consumed_before_early_dispatch_returns():
    source = _send_message_source()
    consume = source.index("COMPOSER_CHIP_STATE.consume_memory_request()")
    reset_button = source.index("_memory_button.setChecked(_memory_default)")
    first_focus_return = source.index("if mode_decision.focus_action == 'start':")
    assert consume < first_focus_return
    assert reset_button < first_focus_return
    assert "_chip_memory_on = bool(_memory_requested)" in source
