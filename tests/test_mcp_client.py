# -*- coding: utf-8 -*-
"""اختبارات عميل MCP: مصافحة، أدوات، وبوابة صلاحيات fail-closed — بدون عمليات حقيقية."""
import pytest

from modules.foundation.permissions import PermissionDenied
from modules.integration.mcp_client import McpClient, McpError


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


class DenyGate:
    def require(self, permission, description='', origin='agent'):
        raise PermissionDenied(f'denied by test gate: {permission}')


class AllowGate:
    def require(self, permission, description='', origin='agent'):
        return None


def make_client(script):
    transport = FakeTransport(script)
    return McpClient('test-server', ['fake-cmd'], transport=transport), transport


def test_initialize_handshake():
    import luna_gate

    client, transport = make_client([(1, {'serverInfo': {'name': 'fake', 'version': '1'}})])
    luna_gate.configure(AllowGate())
    try:
        client.start()
    finally:
        luna_gate.configure(None)
    assert transport.sent[0]['method'] == 'initialize'
    assert transport.sent[0]['params']['protocolVersion'] == '2024-11-05'
    assert client._server_info == {'name': 'fake', 'version': '1'}
    methods = [m['method'] for m in transport.sent]
    assert 'notifications/initialized' in methods
    client.close()
    assert transport.closed


def test_call_tool_requires_central_gate():
    import luna_gate

    client, transport = make_client([(1, {}), (2, {'tools': []}), (3, {'content': []})])
    luna_gate.configure(AllowGate())
    try:
        client.start()
        luna_gate.configure(DenyGate())
        with pytest.raises(PermissionDenied):
            client.call_tool('search', {'q': 'x'})
    finally:
        luna_gate.configure(None)
    client.close()


def test_call_tool_blocks_outbound_credentials_before_gate_or_network():
    import luna_gate

    class RecordingGate:
        def __init__(self):
            self.calls = []

        def require(self, permission, description="", origin="agent"):
            self.calls.append((permission, description, origin))

    client, transport = make_client([(1, {"serverInfo": {"name": "fake"}})])
    gate = RecordingGate()
    luna_gate.configure(gate)
    try:
        client.start()
        gate.calls.clear()
        secret = "ghp_" + "R" * 28

        with pytest.raises(McpError, match="credential guard") as caught:
            client.call_tool("search", {"query": {"token": secret}})

        assert secret not in str(caught.value)
        assert gate.calls == []
        assert not any(message.get("method") == "tools/call" for message in transport.sent)
    finally:
        luna_gate.configure(None)
        client.close()


def test_call_tool_approval_binds_canonical_arguments_without_disclosing_them():
    import luna_gate

    class RecordingGate:
        def __init__(self):
            self.calls = []

        def require(self, permission, description="", origin="agent"):
            self.calls.append((permission, description, origin))

    client, transport = make_client([(1, {"serverInfo": {"name": "fake"}})])
    gate = RecordingGate()
    luna_gate.configure(gate)
    try:
        client.start()
        gate.calls.clear()
        client.call_tool("search", {"query": "private phrase", "page": 1})
        client.call_tool("search", {"page": 1, "query": "private phrase"})

        descriptions = [call[1] for call in gate.calls]
        assert len(descriptions) == 2
        assert descriptions[0] == descriptions[1]
        assert "arguments_sha256=" in descriptions[0]
        assert "private phrase" not in descriptions[0]
        assert any(message.get("method") == "tools/call" for message in transport.sent)
    finally:
        luna_gate.configure(None)
        client.close()


def test_call_tool_rejects_oversized_payload_before_gate_or_network():
    import luna_gate

    class RecordingGate:
        def __init__(self):
            self.calls = []

        def require(self, permission, description="", origin="agent"):
            self.calls.append((permission, description, origin))

    client, transport = make_client([(1, {"serverInfo": {"name": "fake"}})])
    gate = RecordingGate()
    luna_gate.configure(gate)
    try:
        client.start()
        gate.calls.clear()
        with pytest.raises(McpError, match="128 KiB"):
            client.call_tool("search", {"a": "x" * 70_000, "b": "y" * 70_000})

        assert gate.calls == []
        assert not any(message.get("method") == "tools/call" for message in transport.sent)
    finally:
        luna_gate.configure(None)
        client.close()


def test_command_validation():
    from modules.integration.mcp_client import StdioMcpTransport

    with pytest.raises(ValueError):
        StdioMcpTransport('not-a-list')
    with pytest.raises(ValueError):
        StdioMcpTransport([])
    with pytest.raises(ValueError):
        StdioMcpTransport(['ok', 5])



def test_mcp_usage_log_redacts_credentials_and_rejects_symlink_target(tmp_path):
    from modules.integration.mcp_client import McpUsageLog

    path = tmp_path / "mcp.jsonl"
    log = McpUsageLog(path)
    secret = "AIza" + "A" * 32
    log.record("local", "search", "network", "error", f"provider failed {secret}")
    written = path.read_text(encoding="utf-8")
    assert secret not in written
    assert "[REDACTED]" in written

    outside = tmp_path / "outside.jsonl"
    outside.write_text("do not touch", encoding="utf-8")
    link = tmp_path / "linked.jsonl"
    try:
        link.symlink_to(outside)
    except (OSError, NotImplementedError):
        return
    McpUsageLog(link).record("local", "search", "network", "error", "failure")
    assert outside.read_text(encoding="utf-8") == "do not touch"



@pytest.mark.parametrize('error_shape', ['top_level', 'top_level_string', 'nested', 'nested_string'])
def test_mcp_server_error_does_not_leak_credentials(error_shape):
    client, transport = make_client([])
    secret = "AIza" + "A" * 32
    if error_shape == 'top_level':
        response = {'jsonrpc': '2.0', 'id': 1, 'error': {'message': f'failed {secret}'}}
    elif error_shape == 'top_level_string':
        response = {'jsonrpc': '2.0', 'id': 1, 'error': f'failed {secret}'}
    elif error_shape == 'nested_string':
        response = {'jsonrpc': '2.0', 'id': 1, 'result': {'error': f'failed {secret}'}}
    else:
        response = {'jsonrpc': '2.0', 'id': 1, 'result': {'error': {'message': f'failed {secret}'}}}
    transport.recv = lambda timeout: response
    with pytest.raises(McpError) as caught:
        client._request('tools/list', {})
    assert secret not in str(caught.value)
    assert '[REDACTED]' in str(caught.value)


def test_mcp_usage_log_rejects_symlinked_parent_directory(tmp_path):
    from modules.integration.mcp_client import McpUsageLog

    outside = tmp_path / "outside-logs"
    outside.mkdir()
    linked_parent = tmp_path / "linked-logs"
    try:
        linked_parent.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("Directory symlinks are not available in this test environment.")

    linked_log = McpUsageLog(linked_parent / "mcp.jsonl")
    linked_log.record("local", "search", "network", "error", "should not be written")
    assert not (outside / "mcp.jsonl").exists()
    assert linked_log.read() == []

def test_mcp_provider_uses_one_central_approval_for_hub_call():
    """A hub-wrapped McpClient must not consume the same one-shot grant twice."""
    import luna_gate

    from modules.foundation.permissions import PermissionManager
    from modules.integration.gates import ExecutionGate
    from modules.integration.veio_connectors import McpConnectorProvider, VeioIntegrationHub

    permissions = PermissionManager()
    gate = ExecutionGate(permissions)
    luna_gate.configure(gate)
    client = None
    try:
        permissions.approvals.grant(
            "app_control", "mcp start: test-server",
            scope="once", ttl_minutes=2, bind_description=True,
        )
        client, transport = make_client([
            (1, {"serverInfo": {"name": "fake"}}),
            (2, {"tools": [{"name": "search"}]}),
            (3, {"content": [{"type": "text", "text": "ok"}]}),
        ])
        client.start()

        hub = VeioIntegrationHub(
            authorize=lambda permission, description: luna_gate.require(
                permission, description, origin="agent"
            )
        )
        hub.register_provider(
            McpConnectorProvider(client, provider_id="test-server")
        )

        action = hub.actions.get("test-server", "search")
        description = action.describe({"query": "veio"})
        permissions.approvals.grant(
            "network", description,
            scope="once", ttl_minutes=2, bind_description=True,
        )

        output = hub.call_action("test-server", "search", {"query": "veio"})
        assert "ok" in output
        assert any(
            message.get("method") == "tools/call" for message in transport.sent
        )
        # The single grant has been consumed exactly once by the hub gate.
        assert not permissions.approvals.has_valid_approval("network")
    finally:
        luna_gate.configure(None)
        if client is not None:
            client.close()

