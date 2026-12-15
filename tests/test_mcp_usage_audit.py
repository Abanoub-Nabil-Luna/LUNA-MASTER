# -*- coding: utf-8 -*-
"""المرحلة 14 — تدقيق صلاحيات كل أداة MCP وسجل الاستخدام — بلا عمليات حقيقية."""
from __future__ import annotations

import json

import pytest

from modules.foundation.permissions import PermissionDenied
from modules.integration.mcp_client import McpClient, McpError, McpUsageLog


class FakeTransport:
    """نقل مزيف: يرد برسائل محددة مسبقًا لكل إرسال بمعرف."""

    def __init__(self, script):
        self.script = list(script)
        self.sent: list[dict] = []
        self.closed = False
        self._queue = None

    def connect(self):
        pass

    def send(self, message):
        self.sent.append(dict(message))
        rid = message.get('id')
        if rid is None:
            self._queue = {'jsonrpc': '2.0', 'result': {}}
            return
        for exp_id, result in list(self.script):
            if exp_id == rid:
                self.script.remove((exp_id, result))
                self._queue = {'jsonrpc': '2.0', 'id': rid, 'result': result}
                return
        self._queue = {'jsonrpc': '2.0', 'id': rid, 'result': {}}

    def recv(self, timeout):
        item = self._queue
        self._queue = None
        if item is None:
            raise McpError('لا توجد رسالة في النقل المزيف.')
        return item

    def close(self):
        self.closed = True


class AllowGate:
    def require(self, permission, description='', origin='agent'):
        return None


class DenyGate:
    def require(self, permission, description='', origin='agent'):
        raise PermissionDenied(f'denied by test gate: {permission}')


def make_client(script, **kwargs):
    transport = FakeTransport(script)
    client = McpClient('audit-server', ['fake-cmd'], transport=transport, **kwargs)
    return client, transport


def test_usage_log_records_and_reads_with_filters(tmp_path):
    log = McpUsageLog(tmp_path / 'mcp_usage.jsonl')
    log.record('srv', 'search', 'privacy_read', 'granted')
    log.record('srv', 'delete', 'fs_write', 'denied', 'PermissionDenied: no')
    log.record('other', 'search', 'app_control', 'granted')

    rows = log.read(limit=10)
    assert [r['decision'] for r in rows] == ['granted', 'denied', 'granted']  # الأحدث أولًا
    only_srv = log.read(server='srv')
    assert len(only_srv) == 2 and all(r['server'] == 'srv' for r in only_srv)
    only_tool = log.read(tool='delete')
    assert len(only_tool) == 1 and only_tool[0]['permission'] == 'fs_write'
    assert only_tool[0]['decision'] == 'denied'
    assert only_tool[0]['error'].startswith('PermissionDenied')


def test_usage_log_never_stores_argument_values(tmp_path):
    log = McpUsageLog(tmp_path / 'mcp_usage.jsonl')
    log.record('srv', 'search', 'app_control', 'granted')
    text = (tmp_path / 'mcp_usage.jsonl').read_text(encoding='utf-8')
    entry = json.loads(text.strip())
    # مفاتيح ثابتة فقط: لا مكان لأي وسائط أو أسرار.
    assert set(entry.keys()) == {'ts', 'server', 'tool', 'permission', 'decision', 'error'}
    assert 'top-secret' not in text


def test_usage_log_rotates_when_over_limit(tmp_path):
    log = McpUsageLog(tmp_path / 'mcp_usage.jsonl', max_bytes=64 * 1024)
    filler = 'x' * 120
    for _ in range(600):
        log.record('srv', filler, 'app_control', 'granted')
    rotated = tmp_path / 'mcp_usage.1.jsonl'
    assert rotated.exists()
    current = tmp_path / 'mcp_usage.jsonl'
    assert current.stat().st_size <= 64 * 1024 + 4096
    assert len(log.read(limit=5)) == 5


def test_call_tool_uses_per_tool_permission_and_logs_grant(tmp_path):
    import luna_gate

    log = McpUsageLog(tmp_path / 'mcp_usage.jsonl')
    client, _transport = make_client(
        [(1, {'serverInfo': {}}), (2, {'content': []})],
        usage_log=log, tool_permissions={'search': 'privacy_read'})
    luna_gate.configure(AllowGate())
    try:
        client.start()
        client.call_tool('search', {'q': 'top-secret'})
    finally:
        luna_gate.configure(None)
    client.close()
    rows = log.read(tool='search')
    assert len(rows) == 1
    assert rows[0]['permission'] == 'privacy_read'
    assert rows[0]['decision'] == 'granted'
    # قيمة الوسيط لم تُسجل إطلاقًا.
    assert 'top-secret' not in (tmp_path / 'mcp_usage.jsonl').read_text(encoding='utf-8')


def test_denied_call_is_logged_then_raised(tmp_path):
    import luna_gate

    log = McpUsageLog(tmp_path / 'mcp_usage.jsonl')
    client, _transport = make_client([(1, {'serverInfo': {}}), (2, {'content': []})], usage_log=log)
    luna_gate.configure(AllowGate())
    try:
        client.start()
        luna_gate.configure(DenyGate())
        with pytest.raises(PermissionDenied):
            client.call_tool('delete_all', {})
    finally:
        luna_gate.configure(None)
    client.close()
    rows = log.read(tool='delete_all')
    assert len(rows) == 1 and rows[0]['decision'] == 'denied'


def test_server_error_is_logged_as_error(tmp_path):
    import luna_gate

    log = McpUsageLog(tmp_path / 'mcp_usage.jsonl')
    client, _transport = make_client(
        [(1, {'serverInfo': {}}), (2, {'error': {'message': 'boom'}}), (3, {}), (4, {})],
        usage_log=log)
    luna_gate.configure(AllowGate())
    try:
        client.start()
        with pytest.raises(McpError):
            client.call_tool('flaky', {})
    finally:
        luna_gate.configure(None)
    client.close()
    rows = log.read(tool='flaky')
    assert len(rows) == 1 and rows[0]['decision'] == 'error'
    assert 'boom' in rows[0]['error']


def test_start_denial_is_logged(tmp_path):
    import luna_gate

    log = McpUsageLog(tmp_path / 'mcp_usage.jsonl')
    client, _transport = make_client([(1, {'serverInfo': {}})], usage_log=log)
    luna_gate.configure(DenyGate())
    with pytest.raises(PermissionDenied):
        client.start()
    luna_gate.configure(None)
    rows = log.read(tool='(server_start)')
    assert len(rows) == 1 and rows[0]['decision'] == 'denied'


def test_audit_policy_exposes_default_and_overrides(tmp_path):
    log = McpUsageLog(tmp_path / 'mcp_usage.jsonl')
    client, _transport = make_client([], usage_log=log, tool_permissions={'search': 'privacy_read'})
    policy = client.audit_policy()
    assert policy['server'] == 'audit-server'
    assert policy['default_permission'] == 'app_control'
    assert policy['overrides'] == {'search': 'privacy_read'}
    assert policy['usage_log_enabled'] is True
    assert client.permission_for_tool('anything') == 'app_control'
    assert client.permission_for_tool('search') == 'privacy_read'


def test_invalid_policy_names_are_rejected():
    with pytest.raises(ValueError):
        McpClient('s', ['c'], tool_permissions={'': 'privacy_read'})
    with pytest.raises(ValueError):
        McpClient('s', ['c'], tool_permissions={'search': ''})
