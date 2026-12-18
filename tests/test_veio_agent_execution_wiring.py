# -*- coding: utf-8 -*-
"""Static contract checks for the desktop application's durable agent dispatch."""
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]


def test_natural_agent_requests_are_sent_to_durable_runtime_not_legacy_worker():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    match = re.search(
        r"# Automatic capability orchestration: all agent-routed natural requests now"
        r".*?(?=\n\s*# رقاقة Team)",
        source,
        re.DOTALL,
    )
    assert match, "the automatic agent route must remain explicit in send_message()"
    route = match.group(0)
    assert "_submit_durable_agent_task(full_message" in route
    assert "_launch_tool_agent(" not in route


def test_background_execution_is_default_on_and_can_be_explicitly_disabled():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "os.environ.get('VEIO_BACKGROUND_HOST', '1')" in source
    assert "'0', 'false', 'off', 'no'" in source
    assert "AgentExecutionRuntime(" in source
    assert "_background_host.start()" in source
    assert "store_dir=BASE_DIR / 'lok_data' / 'background_host'" in source
    assert "store_path=BASE_DIR / 'lok_data' / 'background_host' / 'task_board.json'" in source
    assert "store_dir=BASE_DIR / 'lok_data' / 'background_host' / 'agent_execution'" in source


def test_durable_agent_requires_final_verification_and_keeps_approval_gates():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    runtime = (ROOT / "modules/core/agents/veio_agent_execution_runtime.py").read_text(
        encoding="utf-8"
    )
    assert "verify='always'" in source
    assert "result.verified is not True" in source
    assert "TaskExecutionInterrupted" in source
    assert '"external": True' in runtime
    assert '"permission": "plugin_execute"' in runtime
    assert "_background_host.approvals.resolve(" in source


def test_agent_execution_bridge_uses_queued_qt_safe_signals():
    source = (ROOT / "modules/ui/agent_execution_bridge.py").read_text(encoding="utf-8")
    assert "class AgentExecutionBridge(QObject)" in source
    assert "confirmationRequested = Signal(object, str)" in source
    assert "progressRequested = Signal(str, str, str)" in source
    assert "self.confirmationRequested.connect(self._handle_confirmation)" in source
    assert "self.approvalRequested.connect(self._handle_approval)" in source



def test_legacy_tool_agent_entry_point_is_a_durable_compatibility_wrapper():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    match = re.search(
        r"def _launch_tool_agent\(task, mode_decision=None\):"
        r".*?(?=\ndef _launch_eval\(\):)",
        source,
        re.DOTALL,
    )
    assert match, "all legacy ToolAgent callers must retain a compatibility entry point"
    wrapper = match.group(0)
    assert "_submit_durable_agent_task(task, mode_decision=mode_decision)" in wrapper
    assert "ToolAgentWorker(" not in wrapper
    assert "tool_agent_worker" not in source
    assert "ToolAgentWorker" not in source


def test_agent_page_adds_user_request_before_durable_dispatch():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    match = re.search(
        r"def launch_agent_from_page\(visual=False\):"
        r".*?(?=\nagent_tools_button\.clicked\.connect\(lambda: launch_agent_from_page\(False\)\))",
        source,
        re.DOTALL,
    )
    assert match
    block = match.group(0)
    assert block.index("add_chat_message('أنت', task)") < block.index("_launch_tool_agent(task)")


def test_task_approval_and_terminal_events_are_scoped_to_durable_tool_tasks():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "if len(source_parts) < 3 or source_parts[0] != 'task':" in source
    assert "if str(meta.get('mode') or '') != 'tools':" in source
    assert source.count("if not details.get('managed'):") >= 4


def test_busy_state_tracks_all_active_durable_tool_tasks():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    match = re.search(
        r"def _sync_durable_agent_busy\(\):.*?(?=\n\s*def _durable_agent_progress)",
        source,
        re.DOTALL,
    )
    assert match
    block = match.group(0)
    assert "_DURABLE_AGENT_RUNTIME.overview().get('tasks', [])" in block
    assert "durable.get('reconciliation_required')" in block
    assert "outcome_state" in block


def test_durable_agent_reaps_unused_central_permission_grants():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    grant_start = source.index("def _grant_agent_permission(")
    grant_end = source.index("\ndef _publish_foundation_event(", grant_start)
    grant_block = source[grant_start:grant_end]
    assert "return_approval_id=False" in grant_block
    assert "if return_approval_id:" in grant_block
    assert "return approval_id" in grant_block
    assert grant_block.index("approval_id = str(getattr(approval") < grant_block.index(
        'LOK.audit("agent_permission_granted"'
    )

    executor_start = source.index("def _execute_durable_agent_step(")
    executor_end = source.index("\n        _DURABLE_AGENT_RUNTIME = AgentExecutionRuntime(", executor_start)
    executor_block = source[executor_start:executor_end]
    assert "pending_permission_grant_ids = []" in executor_block
    assert "approvals.revoke(" in executor_block
    assert "pending_permission_grant_ids[:] = still_pending" in executor_block
    assert "still_pending.append(approval_id)" in executor_block
    assert "pending_permission_grant_ids.clear()" not in executor_block
    assert "grant_permission=_grant_durable_tool_permission" in executor_block
    assert "revoke_pending_permissions=_revoke_durable_tool_permissions" in executor_block
    assert "finally:\n                _revoke_durable_tool_permissions()" in executor_block
