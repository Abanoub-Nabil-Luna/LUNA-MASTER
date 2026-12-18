# -*- coding: utf-8 -*-
"""اختبارات مركز التكاملات الموحد + صندوق الموافقات (بوابة الصلاحيات إلزامية)."""
from __future__ import annotations

import time

import pytest

from modules.foundation.events import EventBus
from modules.foundation.permissions import (PermissionDenied,
                                            PermissionManager)
from modules.core.veio_approval_inbox import (ApprovalInbox,
                                              ApprovalInboxError)
from modules.core.veio_task_board import TaskBoard
from modules.integration.veio_connectors import (ConnectorAction,
                                                 ConnectorError,
                                                 ConnectorProvider,
                                                 ConnectorTrigger,
                                                 ConnectionManager,
                                                 McpConnectorProvider,
                                                 RateLimiter, VeioIntegrationHub,
                                                 retry_with_backoff)


# --- عقد الموصل -----------------------------------------------------------------

class _FakeProvider(ConnectorProvider):
    id = 'fake'
    display_name = 'Fake App'

    def app_catalog(self):
        return [{'app': 'send_message', 'description': 'يرسل رسالة',
                 'provider': 'fake'}]

    def actions(self):
        return [ConnectorAction(provider='fake', name='send_message',
                                description='يرسل رسالة', permission='network',
                                destructive=True),
                ConnectorAction(provider='fake', name='list_items',
                                description='قراءة', permission='network',
                                destructive=False)]

    def triggers(self):
        return [ConnectorTrigger(provider='fake', name='new_message',
                                 kind='webhook')]

    def call_action(self, action, args, connection):
        return f'ok:{action}'


def _hub(authorize=None):
    hub = VeioIntegrationHub(authorize=authorize)
    hub.register_provider(_FakeProvider(),
                          rate_limit=RateLimiter(100, 1.0))
    return hub


def test_register_provider_populates_registries():
    hub = _hub(authorize=lambda p, d: None)
    assert hub.provider_ids() == ['fake']
    assert hub.actions.count() == 2
    assert hub.actions.list(destructive=True)[0].name == 'send_message'
    assert hub.triggers.list(kind='webhook')[0].name == 'new_message'
    assert hub.catalog.count() == 1
    assert hub.catalog.search('send')[0]['app'] == 'send_message'


def test_call_action_requires_gate_fail_closed():
    hub = _hub(authorize=None)
    with pytest.raises(ConnectorError, match='fail-closed'):
        hub.call_action('fake', 'list_items')


def test_call_action_denied_by_gate():
    calls = []

    def deny(permission, description):
        calls.append((permission, description))
        raise PermissionDenied('denied by test gate')

    hub = _hub(authorize=deny)
    with pytest.raises(PermissionDenied):
        hub.call_action('fake', 'list_items')
    assert calls and calls[0][0] == 'network'
    assert 'fake.list_items' in calls[0][1]


def test_call_action_blocks_outbound_credentials_before_gate_or_provider():
    authorizations = []
    provider_calls = []
    provider = _FakeProvider()
    provider.call_action = lambda action, args, connection: provider_calls.append(action)
    hub = VeioIntegrationHub(
        authorize=lambda permission, description: authorizations.append((permission, description))
    )
    hub.register_provider(provider)
    secret = "ghp_" + "Q" * 28

    with pytest.raises(ConnectorError, match="credential guard") as caught:
        hub.call_action("fake", "send_message", {"message": {"access_token": secret}})

    assert secret not in str(caught.value)
    assert authorizations == []
    assert provider_calls == []


def test_call_action_approval_binds_canonical_payload_without_disclosing_it():
    descriptions = []
    hub = _hub(authorize=lambda permission, description: descriptions.append(description))

    hub.call_action("fake", "list_items", {"query": "private phrase", "page": 1})
    hub.call_action("fake", "list_items", {"page": 1, "query": "private phrase"})
    hub.call_action("fake", "list_items", {"query": "different phrase", "page": 1})

    assert len(descriptions) == 3
    assert descriptions[0] == descriptions[1]
    assert descriptions[0] != descriptions[2]
    assert "arguments_sha256=" in descriptions[0]
    assert "private phrase" not in descriptions[0]
    assert "different phrase" not in descriptions[2]


def test_call_action_success_and_unregistered_refusal():
    hub = _hub(authorize=lambda p, d: None)
    assert hub.call_action('fake', 'list_items') == 'ok:list_items'
    with pytest.raises(ConnectorError, match='unregistered action'):
        hub.call_action('fake', 'not_registered')


def test_call_action_requires_live_connection_when_account_given():
    hub = _hub(authorize=lambda p, d: None)
    with pytest.raises(ConnectorError, match='no live connection'):
        hub.call_action('fake', 'list_items', account='user@x.com')
    hub.connections.connect(provider='fake', account='user@x.com',
                            scopes=('read',), token_ref='vault:ref-1')
    assert hub.call_action('fake', 'list_items', account='user@x.com') == 'ok:list_items'


def test_rate_limiter_blocks_burst():
    limiter = RateLimiter(2, 60.0)
    base = time.monotonic()
    assert limiter.acquire(base) and limiter.acquire(base + 1)
    assert not limiter.acquire(base + 2)
    assert limiter.acquire(base + 61.0)


def test_retry_backoff_retries_temporary_only():
    sleeps = []
    state = {'n': 0}

    def temporary():
        state['n'] += 1
        if state['n'] < 3:
            raise ConnectionError('boom')
        return 'recovered'

    assert retry_with_backoff(temporary, max_attempts=4, base_delay=0.01,
                              sleep=sleeps.append) == 'recovered'
    assert len(sleeps) == 2

    def final():
        raise ValueError('bad input')

    with pytest.raises(ConnectorError, match='no retry'):
        retry_with_backoff(final, max_attempts=3, sleep=sleeps.append)


# --- عميل MCP -----------------------------------------------------------------

class _FakeMcpClient:
    def list_tools(self):
        return [{'name': 'search_web', 'description': 'بحث الويب'}]

    def call_tool(self, name, args):
        assert name == 'search_web'
        return f'results for {args}'


def test_mcp_provider_bridges_existing_client():
    provider = McpConnectorProvider(_FakeMcpClient(), provider_id='my-mcp')
    assert provider.app_catalog()[0]['app'] == 'search_web'
    hub = _hub(authorize=lambda p, d: None)
    hub.register_provider(provider)
    assert hub.call_action('my-mcp', 'search_web', {'q': 'veio'}) == 'results for {\'q\': \'veio\'}'


def test_mcp_provider_requires_client():
    with pytest.raises(ConnectorError):
        McpConnectorProvider(None)


# --- الاتصالات ------------------------------------------------------------------

def test_connection_lifecycle_and_no_secret_in_dict():
    mgr = ConnectionManager()
    conn = mgr.connect(provider='Gmail', account='User@X.com',
                       scopes=('read', 'send'), token_ref='vault:abc')
    assert conn['status'] == 'connected'
    assert conn['token_ref'] == 'vault:abc'
    assert mgr.get('gmail', 'user@x.com') is not None
    assert mgr.revoke('gmail', 'user@x.com', reason='test') is True
    assert mgr.get('gmail', 'user@x.com') is None
    assert mgr.revoke('gmail', 'user@x.com') is False
    assert mgr.list()[0]['token_ref'] == ''
    with pytest.raises(ConnectorError):
        mgr.connect(provider='', account='x')


# --- صندوق الموافقات ---------------------------------------------------------------

def _inbox():
    bus = EventBus()
    return bus, ApprovalInbox(bus, PermissionManager())


def test_unknown_approval_request_ids_are_redacted_from_errors():
    _, inbox = _inbox()
    secret = "ghp_" + "S" * 28

    with pytest.raises(ApprovalInboxError) as resolved:
        inbox.resolve(secret, approved=True)
    with pytest.raises(ApprovalInboxError) as cancelled:
        inbox.cancel(secret)
    with pytest.raises(PermissionDenied) as authorized:
        inbox.authorize(secret)

    for error in (resolved.value, cancelled.value, authorized.value):
        assert secret not in str(error)
        assert "[redacted token]" in str(error).lower()


def test_approval_request_lifecycle():
    bus, inbox = _inbox()
    events = []
    bus.subscribe('*', lambda e: events.append(e.name))
    req = inbox.submit(action='إرسال بريد إلى a@b.c بالمحتوى X', permission='network',
                       target='a@b.c', data_summary='نص الرسالة', source='event:k1')
    assert req.status == 'pending'
    assert 'approval.requested' in events
    resolved = inbox.resolve(req.id, approved=True, reason='وافقت')
    assert resolved['status'] == 'approved' and resolved['approval_id']
    assert 'approval.resolved' in events
    assert inbox.get(req.id)['status'] == 'approved'


def test_approval_denial_does_not_grant_permission():
    bus, inbox = _inbox()
    req = inbox.submit(action='حذف ملف', permission='fs_write')
    inbox.resolve(req.id, approved=False, reason='لا')
    pm = inbox._permissions
    assert pm.approvals.has_valid_approval('fs_write') is False


def test_authorize_requires_approved_request():
    bus, inbox = _inbox()
    req = inbox.submit(action='إرسال رسالة', permission='network')
    with pytest.raises(PermissionDenied, match='not approved'):
        inbox.authorize(req.id)
    inbox.resolve(req.id, approved=True)
    # الاستهلاك مرة واحدة (once) — الطلب الثاني يُرفض من البوابة المركزية
    inbox.authorize(req.id)
    with pytest.raises(PermissionDenied):
        inbox.authorize(req.id)


def test_authorize_rejects_modified_action_fail_closed():
    bus, inbox = _inbox()
    req = inbox.submit(action='إرسال إلى a@b.c', permission='network')
    inbox.resolve(req.id, approved=True)
    with pytest.raises(PermissionDenied, match='re-approval'):
        inbox.authorize(req.id, action='إرسال إلى evil@b.c')


def test_approval_expiry_fails_closed():
    bus, inbox = _inbox()
    req = inbox.submit(action='فعل سريع', permission='network', ttl_minutes=1)
    req_dict = inbox.get(req.id)
    assert req_dict['expires_at']
    with pytest.raises(ApprovalInboxError):
        inbox.resolve('nope', approved=True)


def test_inbox_requires_dependencies():
    bus = EventBus()
    with pytest.raises(ApprovalInboxError):
        ApprovalInbox(bus, None)
    with pytest.raises(ApprovalInboxError):
        ApprovalInbox(bus, PermissionManager(), default_ttl_minutes=0)


def test_emergency_reset_blocks_authorized_action():
    bus, inbox = _inbox()
    req = inbox.submit(action='تشغيل أمر', permission='shell')
    inbox.resolve(req.id, approved=True)
    inbox._permissions.reset_session()
    with pytest.raises(PermissionDenied):
        inbox.authorize(req.id)


def test_submit_result_cannot_mutate_internal_approval_request():
    _, inbox = _inbox()
    exposed = inbox.submit(action='إرسال رسالة', permission='network')
    exposed.status = 'approved'
    exposed.permission = 'shell'
    exposed.action = 'تشغيل أمر خطير'
    assert inbox.get(exposed.id)['status'] == 'pending'
    assert inbox.get(exposed.id)['permission'] == 'network'
    assert inbox.get(exposed.id)['action'] == 'إرسال رسالة'


def test_approved_request_expires_and_revokes_unused_central_grant():
    from datetime import datetime, timedelta, timezone

    _, inbox = _inbox()
    req = inbox.submit(action='إرسال رسالة', permission='network', ttl_minutes=1)
    inbox.resolve(req.id, approved=True)
    stored = inbox._requests[req.id]
    approval_id = stored.approval_id
    stored.expires_at = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
    with pytest.raises(PermissionDenied, match='expired'):
        inbox.authorize(req.id)
    assert inbox.get(req.id)['status'] == 'expired'
    assert not inbox._permissions.approvals.has_valid_approval('network')
    assert inbox._permissions.approvals.revoke(approval_id) is False


def test_authorize_returns_a_copy_of_internal_request():
    _, inbox = _inbox()
    req = inbox.submit(action='إرسال رسالة', permission='network')
    inbox.resolve(req.id, approved=True)
    exposed = inbox.authorize(req.id)
    exposed.action = 'changed after authorization'
    exposed.status = 'pending'
    assert inbox.get(req.id)['action'] == 'إرسال رسالة'
    assert inbox.get(req.id)['status'] == 'consumed'


def test_approval_inbox_central_grant_expires_with_request():
    from datetime import datetime, timezone

    _, inbox = _inbox()
    req = inbox.submit(action='عملية مؤقتة', permission='network', ttl_minutes=2)
    inbox.resolve(req.id, approved=True)
    stored = inbox._requests[req.id]
    approval = inbox._permissions.approvals._approvals[stored.approval_id]
    request_expiry = datetime.fromisoformat(stored.expires_at)
    central_expiry = datetime.fromisoformat(approval.expires_at)
    assert abs((request_expiry - central_expiry).total_seconds()) < 0.1


@pytest.mark.parametrize('ttl', [0, -1, True, 1.5, '5'])
def test_approval_inbox_rejects_invalid_ttl_values(ttl):
    _, inbox = _inbox()
    with pytest.raises(ApprovalInboxError):
        inbox.submit(action='عملية', permission='network', ttl_minutes=ttl)


def test_approval_inbox_rejects_unknown_permission_before_creating_request():
    _, inbox = _inbox()
    with pytest.raises(ApprovalInboxError, match='unknown permission'):
        inbox.submit(action='عملية', permission='root_override')
    assert inbox.list() == []


def test_resolve_rejects_truthy_non_boolean_decisions():
    _, inbox = _inbox()
    request = inbox.submit(action="عملية", permission="network")
    with pytest.raises(ApprovalInboxError, match="boolean"):
        inbox.resolve(request.id, approved="false")
    assert inbox.get(request.id)["status"] == "pending"
    assert inbox._permissions.approvals.has_valid_approval("network") is False


def test_approval_inbox_capacity_never_evicts_an_approved_unused_grant():
    bus = EventBus()
    inbox = ApprovalInbox(bus, PermissionManager(), max_requests=10)
    approved = inbox.submit(action="approved operation", permission="network")
    inbox.resolve(approved.id, approved=True)
    for index in range(9):
        inbox.submit(action=f"pending {index}", permission="fs_read")

    with pytest.raises(ApprovalInboxError, match="inbox is full"):
        inbox.submit(action="must not silently evict approved grant", permission="fs_read")

    assert inbox.get(approved.id)["status"] == "approved"
    inbox.authorize(approved.id)
    assert inbox.get(approved.id)["status"] == "consumed"
    replacement = inbox.submit(action="new operation", permission="fs_read")
    assert inbox.get(replacement.id)["status"] == "pending"


@pytest.mark.parametrize("bad", [True, False, 0, -1, 1001, "10"])
def test_approval_inbox_rejects_invalid_capacity_values(bad):
    with pytest.raises(ApprovalInboxError, match="max_requests"):
        ApprovalInbox(EventBus(), PermissionManager(), max_requests=bad)


def test_approval_inbox_sanitizes_action_target_summary_source_and_reason():
    _, inbox = _inbox()
    google_key = "AIza" + "A" * 32
    github_token = "ghp_" + "B" * 24
    request = inbox.submit(
        action=f"send api_key={google_key}",
        permission="network",
        target=f"account token={github_token}",
        data_summary=f"payload secret={google_key}",
        source=f"event {github_token}",
    )
    exposed = inbox.get(request.id)
    assert google_key not in repr(exposed)
    assert github_token not in repr(exposed)
    assert "[redacted]" in repr(exposed).lower()

    resolved = inbox.resolve(request.id, approved=False, reason=f"denied token={google_key}")
    assert google_key not in repr(resolved)


# --- استمرارية اتصالات التطبيقات ---------------------------------------------------

def test_persistent_connection_survives_manager_restart(tmp_path):
    store = tmp_path / "integrations" / "connections.json"
    first = ConnectionManager(store_path=store)
    created = first.connect(
        provider="Gmail", account="User@Example.com",
        scopes=("mail.read", "mail.send"), token_ref="vault:gmail:user-1",
    )

    assert store.is_file()
    saved = store.read_text(encoding="utf-8")
    assert "vault:gmail:user-1" in saved
    assert "access_token" not in saved.lower()

    restored = ConnectionManager(store_path=store)
    assert restored.get("gmail", "user@example.com") == created
    assert restored.list()[0]["scopes"] == ["mail.read", "mail.send"]


def test_persistent_revoke_is_durable_and_erases_vault_reference(tmp_path):
    store = tmp_path / "connections.json"
    manager = ConnectionManager(store_path=store)
    manager.connect(
        provider="google", account="person@example.com",
        scopes=("drive.read",), token_ref="vault:google:person",
    )

    assert manager.revoke("google", "person@example.com", reason="user disconnected")
    restored = ConnectionManager(store_path=store)
    row = restored.list()[0]
    assert row["status"] == "revoked"
    assert row["token_ref"] == ""
    assert restored.get("google", "person@example.com") is None


def test_second_manager_observes_revocation_from_another_process(tmp_path):
    store = tmp_path / "connections.json"
    first = ConnectionManager(store_path=store)
    first.connect(provider="slack", account="team-a", token_ref="vault:slack:team-a")
    second = ConnectionManager(store_path=store)

    assert second.get("slack", "team-a") is not None
    assert first.revoke("slack", "team-a")
    assert second.get("slack", "team-a") is None
    assert second.list()[0]["status"] == "revoked"


def test_persistent_store_fails_closed_on_corruption_without_resetting(tmp_path):
    store = tmp_path / "connections.json"
    corrupt = '{"schema_version":1,"connections":[}'
    store.write_text(corrupt, encoding="utf-8")

    with pytest.raises(ConnectorError, match="corrupt"):
        ConnectionManager(store_path=store)

    assert store.read_text(encoding="utf-8") == corrupt


def test_persistent_store_rejects_unsupported_schema(tmp_path):
    store = tmp_path / "connections.json"
    store.write_text(
        '{"schema_version":99,"connections":[]}', encoding="utf-8"
    )
    with pytest.raises(ConnectorError, match="schema"):
        ConnectionManager(store_path=store)


def test_persistent_store_rejects_raw_credentials_in_vault_reference():
    manager = ConnectionManager()
    secret = "ghp_" + "Q" * 32
    with pytest.raises(ConnectorError, match="raw credential") as caught:
        manager.connect(provider="github", account="owner", token_ref=secret)
    assert secret not in str(caught.value)


def test_persistent_store_rejects_string_as_scope_collection():
    manager = ConnectionManager()
    with pytest.raises(ConnectorError, match="scopes"):
        manager.connect(provider="google", account="person", scopes="mail.read")


def test_persistent_write_failure_does_not_publish_uncommitted_connection(tmp_path, monkeypatch):
    import modules.integration.veio_connectors as connectors_module

    store = tmp_path / "connections.json"
    manager = ConnectionManager(store_path=store)

    def fail_replace(source, target):
        raise OSError("simulated disk failure")

    monkeypatch.setattr(connectors_module.os, "replace", fail_replace)
    with pytest.raises(ConnectorError, match="could not be written"):
        manager.connect(
            provider="github", account="owner",
            token_ref="vault:github:owner",
        )

    assert manager.get("github", "owner") is None
    assert not list(tmp_path.glob(".connections.json.*.tmp"))


def test_integration_hub_can_receive_persistent_connection_store(tmp_path):
    store = tmp_path / "connections.json"
    hub = VeioIntegrationHub(
        authorize=lambda permission, description: None,
        connection_store_path=store,
    )
    hub.connections.connect(
        provider="fake", account="user", token_ref="vault:fake:user"
    )
    restored = VeioIntegrationHub(
        authorize=lambda permission, description: None,
        connection_store_path=store,
    )
    assert restored.connections.get("fake", "user")["token_ref"] == "vault:fake:user"


def test_persistent_store_rejects_path_traversal(tmp_path):
    from modules.integration.veio_connectors import ConnectorError as _ConnectorError

    with pytest.raises(_ConnectorError):
        ConnectionManager(store_path=tmp_path / ".." / "escaped.json")


def test_persistent_store_rejects_duplicate_accounts_without_reset(tmp_path):
    store = tmp_path / "connections.json"
    row = {
        "provider": "gmail", "account": "user@example.com", "scopes": [],
        "status": "connected", "token_ref": "", 
        "connected_at": "2026-12-16T12:00:00+00:00",
        "revoked_at": "", "revoked_reason": "",
    }
    store.write_text(
        __import__("json").dumps({
            "schema_version": 1, "connections": [row, row],
        }),
        encoding="utf-8",
    )
    original = store.read_text(encoding="utf-8")
    with pytest.raises(ConnectorError, match="duplicate"):
        ConnectionManager(store_path=store)
    assert store.read_text(encoding="utf-8") == original


def test_restore_revoked_adds_metadata_atomically_without_token_reference():
    manager = ConnectionManager()
    restored = manager.restore_revoked(
        provider="mcp",
        account="notion",
        scopes=("read_content",),
        reason="metadata backup import",
    )
    assert restored is True
    assert manager.get("mcp", "notion") is None
    row = manager.list("mcp")[0]
    assert row["status"] == "revoked"
    assert row["token_ref"] == ""
    assert row["scopes"] == ["read_content"]
    assert row["revoked_reason"] == "metadata backup import"


def test_restore_revoked_never_overwrites_an_existing_active_connection():
    manager = ConnectionManager()
    manager.connect(
        provider="mcp", account="notion",
        scopes=("write_content",), token_ref="vault://oauth/notion",
    )
    restored = manager.restore_revoked(
        provider="mcp", account="notion",
        scopes=("read_content",), reason="backup import",
    )
    assert restored is False
    row = manager.get("mcp", "notion")
    assert row["status"] == "connected"
    assert row["scopes"] == ["write_content"]
    assert row["token_ref"] == "vault://oauth/notion"


def test_restore_revoked_persists_a_revoked_record_when_store_is_enabled(tmp_path):
    path = tmp_path / "connections.json"
    manager = ConnectionManager(store_path=path)
    assert manager.restore_revoked(
        provider="mcp", account="notion", scopes=("read_content",)
    )
    restored = ConnectionManager(store_path=path)
    assert restored.get("mcp", "notion") is None
    assert restored.list("mcp")[0]["status"] == "revoked"


def test_restore_revoked_rejects_invalid_scope_values():
    manager = ConnectionManager()
    with pytest.raises(ConnectorError):
        manager.restore_revoked(
            provider="mcp", account="notion", scopes=("bad scope",)
        )


def test_cancelling_pending_approval_publishes_resolution_and_clears_taskboard():
    bus, inbox = _inbox()
    board = TaskBoard(bus)
    events = []
    bus.subscribe('*', lambda event: events.append(event))

    request = inbox.submit(
        action='تشغيل مهمة وكيل',
        permission='plugin_execute',
        source='task:durable-agent-1:durable-agent-1-step-1',
    )
    assert len(board.snapshot()['pending_approvals']) == 1

    cancelled = inbox.cancel(request.id, 'user cancelled the parent task')

    assert cancelled['status'] == 'cancelled'
    assert any(
        event.name == 'approval.resolved'
        and event.payload == {
            'request_id': request.id,
            'decision': 'cancelled',
        }
        for event in events
    )
    assert board.snapshot()['pending_approvals'] == []


def test_cancelling_approved_but_unconsumed_request_revokes_one_shot_grant():
    bus, inbox = _inbox()
    request = inbox.submit(
        action='كتابة ملف محدد',
        permission='fs_write',
        source='task:durable-agent-2:durable-agent-2-step-1',
    )
    approved = inbox.resolve(request.id, approved=True)
    assert approved['status'] == 'approved'
    assert inbox._permissions.approvals.has_valid_approval('fs_write') is True

    cancelled = inbox.cancel(request.id, 'parent task cancelled before execution')

    assert cancelled['status'] == 'cancelled'
    assert inbox._permissions.approvals.has_valid_approval('fs_write') is False
