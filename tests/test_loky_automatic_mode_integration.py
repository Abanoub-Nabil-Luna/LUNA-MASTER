from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / "main.py").read_text(encoding="utf-8")
WORKERS_SRC = (ROOT / "modules" / "workers" / "background.py").read_text(encoding="utf-8")


def test_mode_router_is_used_for_every_chat_request_and_focus_commands():
    assert "from loky_mode_router import choose_mode" in MAIN
    assert "mode_decision = choose_mode(" in MAIN
    assert "if mode_decision.focus_action == 'start':" in MAIN
    assert "if mode_decision.focus_action == 'stop':" in MAIN
    assert "if mode_decision.focus_action == 'status':" in MAIN
    assert "start_focus_session(" in MAIN
    assert "stop_focus_session()" in MAIN


def test_agent_delegation_uses_mode_decision_without_bypassing_existing_router():
    assert "should_route_to_agent(message, has_attachments=bool(attachments_ref()))" in MAIN
    assert "or mode_decision.requires_agent" in MAIN
    assert "_launch_tool_agent(full_message, mode_decision=mode_decision, team_requested=_msg_team)" in MAIN
    assert "[LUNA AUTO MODE:" in MAIN
    assert "لا يمنح أي صلاحية إضافية" in MAIN


def test_normal_chat_and_vision_receive_request_scoped_mode_guidance():
    assert "mode_guidance=mode_decision.guidance" in MAIN
    assert "mode_label=mode_decision.label_ar" in MAIN
    assert "mode_decision.guidance" in MAIN
    assert "Mode guidance is request-scoped" in WORKERS_SRC
    assert "messages, web_sources = list(self.messages), []" in WORKERS_SRC


def test_auto_mode_selection_does_not_persist_or_modify_user_permissions():
    # Router hints are passed as transient prompt context; no mode is written to
    # settings or permission gates merely because a phrase matched.
    assert "PARTIAL_FEATURES.state['automatic_mode']" not in MAIN
    assert "permission_gates" in MAIN
    assert "mode_guidance=mode_decision.guidance" in MAIN


def test_web_context_is_added_without_dropping_selected_mode_guidance():
    assert "messages, web_sources = list(self.messages), []" in WORKERS_SRC
    assert "messages = list(messages)" in WORKERS_SRC
    assert "messages = list(self.messages)" not in MAIN
