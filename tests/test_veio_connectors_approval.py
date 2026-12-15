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
