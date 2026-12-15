# -*- coding: utf-8 -*-
"""دفعة مواءمة الصلاحيات (دفعة 2): عقد المنح المركزي مقابل بوابات التنفيذ.

- _grant_agent_permission في main.py يجب أن يقبل منح app_control لأن أدوات الوكيل
  تعلن permission='app_control' (browser_task، خدمات الصوت، windows_sandbox_launch،
  luna_virtual_prop)؛ وإلا تُرفض هذه الأدوات عند القبول حتى بعد موافقة المستخدم.
- وصف الفعل عند المنح يجب أن يطابق حرفيًا وصف بوابة التنفيذ: الموافقات المربوطة
  (bind_description=True) تطابق التام فقط في ApprovalManager.consume.
- سجل القدرات يجب أن يعكس أن موافقات plugin_execute وواجهة الإضافات موصولة فعلًا.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _read(*parts: str) -> str:
    return ROOT.joinpath(*parts).read_text(encoding='utf-8')


# --------------------------------------------------------------------------- عقد المصدر

def test_agent_grant_allows_app_control():
    source = _read('main.py')
    match = re.search(r'permission not in \{([^}]*)\}', source)
    assert match, 'لم يُعثر على مجموعة الصلاحيات في _grant_agent_permission'
    allowed = {item.strip().strip('"\'') for item in match.group(1).split(',')}
    assert 'app_control' in allowed
    for required in ('network', 'fs_write', 'privacy_read', 'plugin_execute'):
        assert required in allowed


def test_app_control_agent_tools_declared_with_confirmation():
    source = _read('modules', 'services', 'agent_tools.py')
    for fragment in ("'browser_task'", "'start_luna_voice_service'",
                     "'stop_luna_voice_service'", "'windows_sandbox_launch'",
                     '"luna_virtual_prop"'):
        assert fragment in source
    assert "permission='app_control'" in source


def test_effect_gate_descriptions_match_grant_descriptions():
    source = _read('modules', 'services', 'agent_tools.py')
    assert "'app_control', 'browser_task', _BROWSER_TASK_DESCRIPTION" in source
    assert "'app_control', 'start_luna_voice_service', _VOICE_SERVICE_START_DESCRIPTION" in source
    assert "'app_control', 'stop_luna_voice_service', _VOICE_SERVICE_STOP_DESCRIPTION" in source
    assert re.search(r"Tool\('browser_task',\s+_BROWSER_TASK_DESCRIPTION,", source)
    assert re.search(r"Tool\('start_luna_voice_service',\s+_VOICE_SERVICE_START_DESCRIPTION,", source)
    assert re.search(r"Tool\('stop_luna_voice_service',\s+_VOICE_SERVICE_STOP_DESCRIPTION,", source)


def test_wasm_plugin_runtime_row_reflects_wired_approvals():
    source = _read('modules', 'core', 'core_foundation', 'luna_capability_runtime.py')
    assert 'لم تُوصلا بعد' not in source
    assert 'plugin_execute' in source
    assert 'بصمتي الكود والمدخلات' in source


# --------------------------------------------------------------------------- سلوك عقد الموافقات

def test_app_control_bound_approval_satisfies_effect_gate():
    from modules.foundation.permissions import PermissionManager
    from modules.integration.gates import ExecutionGate

    gate = ExecutionGate(PermissionManager())
    description = (
        'start_luna_voice_service: Start a local voice service process '
        '(gateway/livekit/pipecat). Reports honest status. [action:abc123]'
    )
    gate.permissions.approvals.grant(
        'app_control', description, scope='once', ttl_minutes=2, bind_description=True)
    gate.require('app_control', description, origin='agent')


def test_app_control_bound_approval_rejects_mismatched_description():
    from modules.foundation.permissions import PermissionDenied, PermissionManager
    from modules.integration.gates import ExecutionGate

    gate = ExecutionGate(PermissionManager())
    gate.permissions.approvals.grant(
        'app_control',
        'browser_task: Run a browser automation task via the browser-use engine '
        '(optional install). [action:abc123]',
        scope='once', ttl_minutes=2, bind_description=True)
    with pytest.raises(PermissionDenied):
        gate.require(
            'app_control',
            'browser_task: وصف مختلف عن وصف المنح [action:abc123]',
            origin='agent')


def test_app_control_session_approval_from_ui_gate_satisfies_gate():
    from modules.foundation.permissions import PermissionManager
    from modules.integration.gates import ExecutionGate

    gate = ExecutionGate(PermissionManager())
    gate.permissions.approvals.grant(
        'app_control', 'user decision via UI gate', scope='session')
    gate.require('app_control', 'UIA send_keys: Notepad', origin='agent')



def test_grant_result_cannot_mutate_internal_authorization_record():
    from modules.foundation.permissions import ApprovalManager

    manager = ApprovalManager()
    exposed = manager.grant("fs_write", "write report", scope="session")
    exposed.revoked = True
    exposed.permission = "none"
    exposed.description = "changed by caller"

    assert manager.has_valid_approval("fs_write")
    assert not manager.has_valid_approval("none")
    assert manager.audit_log()[-1][2:] == ("fs_write", "write report")


def test_approval_audit_redacts_secrets_in_descriptions_and_reasons():
    from modules.foundation.permissions import ApprovalManager

    manager = ApprovalManager()
    manager.grant("fs_write", "api_key=sk-1234567890abcdef")
    manager.revoke_all("token=ghp_1234567890abcdef")
    audit = manager.audit_log()
    assert "sk-1234567890abcdef" not in repr(audit)
    assert "ghp_1234567890abcdef" not in repr(audit)
    assert "[REDACTED]" in repr(audit)


def test_approval_manager_supports_short_exact_ttl_seconds():
    import time
    from modules.foundation.permissions import ApprovalManager

    manager = ApprovalManager()
    manager.grant("network", "short lease", scope="once", ttl_seconds=0.02)
    time.sleep(0.04)
    assert not manager.has_valid_approval("network")


def test_approval_manager_rejects_ambiguous_or_invalid_ttls():
    from modules.foundation.permissions import ApprovalManager

    manager = ApprovalManager()
    with pytest.raises(ValueError):
        manager.grant("network", "bad", ttl_minutes=1, ttl_seconds=1)
    with pytest.raises(ValueError):
        manager.grant("network", "bad", ttl_seconds=0)


def test_permission_denial_messages_redact_secret_descriptions():
    from modules.foundation.permissions import PermissionDenied, PermissionManager
    from modules.integration.gates import ExecutionGate

    secret = "sk-1234567890abcdef"
    description = f"send request with api_key={secret}"

    with pytest.raises(PermissionDenied) as manager_error:
        PermissionManager().authorize("network", description)
    assert secret not in str(manager_error.value)
    assert "[REDACTED]" in str(manager_error.value)

    with pytest.raises(PermissionDenied) as gate_error:
        ExecutionGate().require("network", description)
    assert secret not in str(gate_error.value)
    assert "[REDACTED]" in str(gate_error.value)



def test_bound_approval_stores_only_sanitized_description_but_matches_raw_action():
    from modules.foundation.permissions import ApprovalManager

    manager = ApprovalManager()
    secret = "ghp_" + "V" * 24
    description = f"send operation with api_key={secret}"
    approval = manager.grant(
        "network", description, scope="once", bind_description=True
    )
    assert secret not in repr(approval)
    assert "[redacted]" in approval.description.lower()
    assert manager.consume("network", description) is True
    assert manager.consume("network", description) is False


@pytest.mark.parametrize(
    "ttl",
    [float("nan"), float("inf"), float("-inf"), 0, -1, True, 30 * 24 * 60 * 60 + 1],
)
def test_approval_manager_rejects_non_finite_or_out_of_range_ttl_seconds(ttl):
    from modules.foundation.permissions import ApprovalManager

    with pytest.raises(ValueError):
        ApprovalManager().grant("network", "bounded lease", ttl_seconds=ttl)


def test_approval_manager_rejects_malformed_permission_scope_and_description_types():
    from modules.foundation.permissions import ApprovalManager

    manager = ApprovalManager()
    with pytest.raises(ValueError, match="unknown permission"):
        manager.grant([], "bad")
    with pytest.raises(ValueError, match="scope"):
        manager.grant("network", "bad", scope=[])
    with pytest.raises(ValueError, match="description must be a string"):
        manager.grant("network", object())


def test_approval_manager_does_not_evict_live_grants_at_capacity():
    from modules.foundation.permissions import (
        Approval,
        ApprovalManager,
        _MAX_APPROVAL_RECORDS,
    )

    manager = ApprovalManager()
    with manager._lock:
        for index in range(_MAX_APPROVAL_RECORDS):
            approval = Approval(
                id=f"capacity-{index}",
                permission="network",
                description="bounded",
                scope="session",
            )
            manager._approvals[approval.id] = approval
    with pytest.raises(RuntimeError, match="capacity reached"):
        manager.grant("network", "one more")
    assert len(manager._approvals) == _MAX_APPROVAL_RECORDS


def test_approval_manager_audit_log_is_bounded_and_returns_a_copy():
    from modules.foundation.permissions import ApprovalManager, _MAX_AUDIT_RECORDS

    manager = ApprovalManager()
    with manager._lock:
        for index in range(_MAX_AUDIT_RECORDS + 25):
            manager._append_audit_locked(("now", "test", "network", str(index)))
    exposed = manager.audit_log()
    assert len(exposed) == _MAX_AUDIT_RECORDS
    assert isinstance(exposed, tuple)
    assert exposed == manager.audit_log()



def test_approval_manager_prunes_expired_and_consumed_records_before_capacity_check():
    from modules.foundation.permissions import Approval, ApprovalManager, _MAX_APPROVAL_RECORDS

    manager = ApprovalManager()
    with manager._lock:
        for index in range(_MAX_APPROVAL_RECORDS):
            manager._approvals[f"expired-{index}"] = Approval(
                id=f"expired-{index}",
                permission="network",
                description="expired",
                scope="once",
                expires_at="2000-01-01T00:00:00+00:00",
                uses_remaining=1,
            )
    fresh = manager.grant("network", "fresh")
    assert fresh.id in manager._approvals
    assert len(manager._approvals) == 1


def test_approval_manager_bounds_approval_descriptions_and_audit_reason_types():
    from modules.foundation.permissions import ApprovalManager, _MAX_APPROVAL_DESCRIPTION_CHARS

    manager = ApprovalManager()
    with pytest.raises(ValueError, match="size limit"):
        manager.grant("network", "x" * (_MAX_APPROVAL_DESCRIPTION_CHARS + 1))
    approval = manager.grant("network", "brief")
    with pytest.raises(ValueError, match="reason must be a string"):
        manager.revoke(approval.id, reason=object())


def test_permission_manager_rejects_malformed_permission_inputs_safely():
    from modules.foundation.permissions import PermissionManager

    manager = PermissionManager()
    assert manager.risk_of([]) == "unknown"
    with pytest.raises(ValueError, match="unknown permission"):
        manager.is_allowed([], "description")
    with pytest.raises(ValueError, match="description must be a string"):
        manager.is_allowed("network", [])
    with pytest.raises(TypeError, match="ApprovalManager"):
        PermissionManager(approvals=object())


def test_computer_permission_mapping_fails_closed_for_non_string_actions():
    from modules.foundation.permissions import APP_CONTROL, computer_permission_for

    assert computer_permission_for(None) == APP_CONTROL
    assert computer_permission_for([]) == APP_CONTROL



def test_execution_gate_requires_boolean_emergency_stop_and_denies_when_set():
    from modules.foundation.permissions import PermissionDenied
    from modules.integration.gates import ExecutionGate

    gate = ExecutionGate()
    with pytest.raises(TypeError, match="boolean"):
        gate.set_emergency_stop("false")
    assert gate.check("fs_read", "read a local file")
    gate.set_emergency_stop(True)
    assert not gate.check("fs_read", "read a local file")
    with pytest.raises(PermissionDenied):
        gate.require("fs_read", "read a local file")
    gate.set_emergency_stop(False)
    assert gate.check("fs_read", "read a local file")


def test_execution_gate_rejects_malformed_permission_description_and_origin():
    from modules.foundation.permissions import PermissionDenied
    from modules.integration.gates import ExecutionGate

    gate = ExecutionGate()
    assert not gate.check([], "read", origin="agent")
    assert not gate.check("fs_read", [], origin="agent")
    assert not gate.check("fs_read", "read", origin="system")
    with pytest.raises(PermissionDenied):
        gate.require("network", "safe text", origin="unknown")


def test_execution_gate_requires_a_real_permission_manager():
    from modules.integration.gates import ExecutionGate

    with pytest.raises(TypeError, match="PermissionManager"):
        ExecutionGate(permissions=object())
