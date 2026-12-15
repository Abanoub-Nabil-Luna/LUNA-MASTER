import pytest
import base64
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'modules' / 'core'))
import luna_integrations as li  # noqa: E402


class FakeResponse:
    def __init__(self, status=200, payload=None, text=None, headers=None):
        self.status_code = status
        self._payload = payload
        self.text = text if text is not None else json.dumps(payload)
        self.headers = headers or {}

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, routes):
        self.routes, self.calls = routes, []

    def get(self, url, headers=None, params=None, timeout=None):
        self.calls.append((url, headers, params))
        for suffix, response in self.routes.items():
            if url.endswith(suffix):
                return response
        return FakeResponse(404, {})


def test_github_repo_validation_and_read_only_paths():
    gh = li.GitHubClient('tok', FakeSession({}))
    for bad in ('', 'a', 'a/b/c', '../x', 'a b/c'):
        try:
            gh.check_repo(bad)
        except li.IntegrationError:
            continue
        raise AssertionError(bad)
    try:
        gh.read_file('a/b', '../secret')
    except li.IntegrationError:
        pass
    else:
        raise AssertionError('path traversal accepted')


def test_github_reads_file_and_never_leaks_token_in_errors():
    content = base64.b64encode('print("hi")'.encode()).decode()
    session = FakeSession({'/repos/o/r/contents/a.py': FakeResponse(200, {'encoding': 'base64', 'content': content}),
                           '/repos/o/r/issues': FakeResponse(200, [{'number': 1, 'title': 'bug', 'state': 'open', 'user': {'login': 'u'}, 'html_url': 'x', 'pull_request': {}}])})
    gh = li.GitHubClient('SECRET123', session)
    assert gh.read_file('o/r', 'a.py') == 'print("hi")'
    issues = gh.list_issues('o/r')
    assert issues[0]['is_pull_request'] is True
    assert session.calls[0][1]['Authorization'] == 'Bearer SECRET123'
    try:
        li.GitHubClient('SECRET123', FakeSession({'/repos/o/x': FakeResponse(401, {})})).repo_info('o/x')
    except li.IntegrationError as exc:
        assert 'SECRET123' not in str(exc) and '401' in str(exc)


def test_github_binary_and_directory_are_rejected():
    binary = base64.b64encode(b'\x00\x01\x02').decode()
    gh = li.GitHubClient('t', FakeSession({'/repos/o/r/contents/b.bin': FakeResponse(200, {'encoding': 'base64', 'content': binary}),
                                           '/repos/o/r/contents/d': FakeResponse(200, [{'name': 'x'}])}))
    for path in ('b.bin', 'd'):
        try:
            gh.read_file('o/r', path)
        except li.IntegrationError:
            continue
        raise AssertionError(path)


def test_mcp_client_streamable_http_roundtrip_uses_json_rpc_and_no_redirects():
    class PostSession:
        def __init__(self):
            self.calls = []

        def post(self, url, data=None, headers=None, timeout=None, allow_redirects=True):
            self.calls.append({
                "url": url, "payload": json.loads(data), "headers": headers,
                "timeout": timeout, "allow_redirects": allow_redirects,
            })
            payload = self.calls[-1]["payload"]
            if "id" not in payload:
                return FakeResponse(202, {}, text="", headers={})
            if payload["method"] == "initialize":
                result = {"protocolVersion": li.MCP_PROTOCOL_VERSION, "capabilities": {}}
                wrapped = {"jsonrpc": "2.0", "id": payload["id"], "result": result}
                return FakeResponse(200, wrapped, headers={"Mcp-Session-Id": "session-1"})
            if payload["method"] == "tools/list":
                result = {"tools": [{
                    "name": "echo", "description": "Echo",
                    "inputSchema": {"properties": {"text": {"type": "string"}}},
                }]}
                return FakeResponse(200, {"jsonrpc": "2.0", "id": payload["id"], "result": result})
            if payload["method"] == "tools/call":
                value = payload["params"]["arguments"]["text"]
                result = {"content": [{"type": "text", "text": "echo:" + value}]}
                return FakeResponse(200, {"jsonrpc": "2.0", "id": payload["id"], "result": result})
            return FakeResponse(400, {"error": "unexpected method"})

    session = PostSession()
    approved = []
    client = li.MCPClient(
        "https://mcp.example.com/mcp",
        session=session,
        authorize=lambda operation: approved.append(operation),
    )
    tools = client.list_tools()
    assert tools[0]["name"] == "echo"
    assert client.call_tool("echo", {"text": "hello"}) == "echo:hello"
    assert approved == ["tools/list", "tools/call:echo"]
    assert [call["payload"]["method"] for call in session.calls] == [
        "initialize", "notifications/initialized", "tools/list", "tools/call"
    ]
    assert all(call["allow_redirects"] is False for call in session.calls)
    assert session.calls[-1]["headers"]["Mcp-Session-Id"] == "session-1"
    assert "MCP-Protocol-Version" not in session.calls[0]["headers"]
    assert all(
        call["headers"]["MCP-Protocol-Version"] == li.MCP_PROTOCOL_VERSION
        for call in session.calls[1:]
    )


def test_http_mcp_client_logs_runtime_operations_without_arguments(tmp_path):
    log = li.McpUsageLog(tmp_path / "mcp_usage.jsonl")

    class PostSession:
        def post(self, url, data=None, headers=None, timeout=None, allow_redirects=True):
            payload = json.loads(data)
            if "id" not in payload:
                return FakeResponse(202, {}, text="", headers={})
            if payload["method"] == "initialize":
                result = {"protocolVersion": li.MCP_PROTOCOL_VERSION, "capabilities": {}}
            elif payload["method"] == "tools/list":
                result = {"tools": [{"name": "echo"}]}
            elif payload["method"] == "tools/call":
                result = {"content": [{"type": "text", "text": "ok"}]}
            else:
                return FakeResponse(400, {})
            return FakeResponse(200, {"jsonrpc": "2.0", "id": payload["id"], "result": result})

    client = li.MCPClient(
        "https://mcp.example.com/mcp",
        session=PostSession(),
        authorize=lambda _operation: None,
        server_name="context7",
        usage_log=log,
    )
    assert client.list_tools()[0]["name"] == "echo"
    assert client.call_tool("echo", {"query": "private-user-query"}) == "ok"
    rows = log.read(server="context7")
    assert [row["tool"] for row in rows] == ["tools/call:echo", "tools/list"]
    assert all(row["decision"] == "granted" for row in rows)
    raw = (tmp_path / "mcp_usage.jsonl").read_text(encoding="utf-8")
    assert "private-user-query" not in raw
    assert '"arguments"' not in raw


def test_http_mcp_client_logs_denied_and_failed_operations(tmp_path):
    log = li.McpUsageLog(tmp_path / "mcp_usage.jsonl")
    denied = li.MCPClient(
        "https://mcp.example.com/mcp",
        session=FakeSession({}),
        authorize=lambda _operation: (_ for _ in ()).throw(PermissionError("blocked")),
        server_name="denied-server",
        usage_log=log,
    )
    with pytest.raises(li.IntegrationError, match="بوابة الشبكة"):
        denied.list_tools()
    denied_rows = log.read(server="denied-server")
    assert denied_rows[0]["decision"] == "denied"
    assert denied_rows[0]["tool"] == "tools/list"

    class BrokenSession:
        def post(self, *args, **kwargs):
            raise OSError("private query must not be logged")

    broken = li.MCPClient(
        "https://mcp.example.com/mcp",
        session=BrokenSession(),
        authorize=lambda _operation: None,
        server_name="broken-server",
        usage_log=log,
    )
    with pytest.raises(li.IntegrationError):
        broken.list_tools()
    failed = log.read(server="broken-server")
    assert failed[0]["decision"] == "error"
    assert failed[0]["error"] == "IntegrationError"
    assert "private query" not in repr(failed)


def test_integration_hub_wires_usage_log_into_mcp_clients(tmp_path):
    log_path = tmp_path / "hub_mcp_usage.jsonl"
    hub = li.IntegrationHub(env={"LUNA_MCP_USAGE_LOG": str(log_path)})
    hub.specs["audit-test"] = {
        "kind": "mcp",
        "url": "https://mcp.example.com/mcp",
        "key_optional": True,
        "help": "optional key",
    }
    client = hub.mcp("audit-test")
    assert client.server_name == "audit-test"
    assert client.usage_log is hub._mcp_usage_log
    assert hub.mcp_usage_report(limit=5) == []


def test_oauth_mcp_client_logs_runtime_operations_without_arguments(tmp_path):
    import luna_oauth

    log = li.McpUsageLog(tmp_path / "oauth_usage.jsonl")
    client = luna_oauth.OAuthMCPClient.__new__(luna_oauth.OAuthMCPClient)
    client.server_name = "oauth-server"
    client.usage_log = log
    client.authorize = lambda _operation: None
    client._run_sync = lambda _factory: [{"name": "oauth-tool"}]
    assert client.list_tools() == [{"name": "oauth-tool"}]
    client._run_sync = lambda _factory: "OAuth result"
    assert client.call_tool("oauth-tool", {"secret": "never-log-me"}) == "OAuth result"
    rows = log.read(server="oauth-server")
    assert [row["tool"] for row in rows] == ["tools/call:oauth-tool", "tools/list"]
    assert all(row["decision"] == "granted" for row in rows)
    raw = (tmp_path / "oauth_usage.jsonl").read_text(encoding="utf-8")
    assert "never-log-me" not in raw
    client.authorize = lambda _operation: (_ for _ in ()).throw(PermissionError("denied"))
    with pytest.raises(PermissionError):
        client.call_tool("blocked", {"secret": "denied-secret"})
    denied = log.read(server="oauth-server")
    assert denied[0]["tool"] == "tools/call:blocked"
    assert denied[0]["decision"] == "denied"
    assert "denied-secret" not in (tmp_path / "oauth_usage.jsonl").read_text(encoding="utf-8")


def test_mcp_client_rejects_unimplemented_negotiated_protocol_version():
    class FutureProtocolSession:
        def __init__(self):
            self.calls = []

        def post(self, url, data=None, headers=None, timeout=None, allow_redirects=True):
            payload = json.loads(data)
            self.calls.append(payload)
            wrapped = {
                "jsonrpc": "2.0",
                "id": payload["id"],
                "result": {"protocolVersion": "2026-07-28", "capabilities": {}},
            }
            return FakeResponse(200, wrapped, headers={})

    session = FutureProtocolSession()
    client = li.MCPClient(
        "https://mcp.example.com/mcp",
        session=session,
        authorize=lambda _operation: None,
    )
    with pytest.raises(li.IntegrationError, match="إصدار بروتوكول غير مدعوم"):
        client.list_tools()
    assert [call["method"] for call in session.calls] == ["initialize"]
    assert client._ready is False


def test_mcp_client_real_streamable_http_roundtrip_on_loopback():
    import asyncio
    import socket
    import threading
    import time
    import uvicorn
    from mcp.server import MCPServer

    server = MCPServer("LUNA loopback MCP")

    @server.tool()
    def echo(text: str) -> str:
        """Echo a value for the Streamable HTTP transport test."""
        return "http-echo:" + text

    # MCPServer builds the real Streamable HTTP ASGI app and owns its lifespan.
    app = server.streamable_http_app(streamable_http_path="/mcp")
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    listener.bind(("127.0.0.1", 0))
    listener.listen()
    port = listener.getsockname()[1]
    web_server = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=port, log_level="critical", lifespan="on")
    )
    thread = threading.Thread(
        target=lambda: asyncio.run(web_server.serve(sockets=[listener])),
        daemon=True,
    )
    thread.start()
    try:
        deadline = time.monotonic() + 8
        while not web_server.started and thread.is_alive() and time.monotonic() < deadline:
            time.sleep(0.02)
        assert web_server.started, "loopback MCP server did not start"

        approved = []
        client = li.MCPClient(
            f"http://127.0.0.1:{port}/mcp",
            authorize=lambda operation: approved.append(operation),
        )
        tools = client.list_tools()
        assert any(tool["name"] == "echo" for tool in tools)
        assert client.call_tool("echo", {"text": "local"}) == "http-echo:local"
        assert approved == ["tools/list", "tools/call:echo"]
    finally:
        web_server.should_exit = True
        thread.join(timeout=8)
        listener.close()


def test_mcp_tool_specs_are_bound_to_live_network_approval():
    hub = li.IntegrationHub(env={})
    specs = {spec["name"]: spec for spec in hub.tool_specs()}
    assert specs["mcp_list_tools"]["permission"] == "network"
    assert specs["mcp_call"]["permission"] == "network"
    assert specs["mcp_list_tools"]["risk"] == "costly"
    assert specs["mcp_call"]["risk"] == "costly"
    assert specs["mcp_list_tools"]["always_confirm"] is True
    assert specs["mcp_call"]["always_confirm"] is True
    # Constructing the hub/specs does not open a transport.
    assert hub._mcp == {}


def test_mcp_client_without_central_authorizer_fails_before_network():
    class Session:
        def __init__(self):
            self.calls = []
        def post(self, *args, **kwargs):
            self.calls.append((args, kwargs))
            return FakeResponse(200, {"jsonrpc": "2.0", "id": 1, "result": {}})

    session = Session()
    client = li.MCPClient("https://mcp.example.com/mcp", session=session)
    try:
        client.list_tools()
    except li.IntegrationError as exc:
        assert "موافقة مركزي" in str(exc)
    else:
        raise AssertionError("MCP client without central authorization must fail closed")
    assert session.calls == []


def test_mcp_client_secret_is_scrubbed_from_transport_errors():
    class BrokenSession:
        def post(self, *args, **kwargs):
            raise RuntimeError("connection failed TOP_SECRET_VALUE")

    client = li.MCPClient(
        "https://mcp.example.com/mcp",
        session=BrokenSession(),
        secrets=["TOP_SECRET_VALUE"],
    )
    try:
        client._post({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    except li.IntegrationError as exc:
        assert "TOP_SECRET_VALUE" not in str(exc)
        assert "RuntimeError" in str(exc)
    else:
        raise AssertionError("transport error should be surfaced safely")


def test_mcp_requires_https_except_loopback_and_rejects_embedded_credentials():
    for url in (
        'http://example.com/mcp',
        'ftp://x/y',
        'example.com',
        'https://user:password@example.com/mcp',
        'https://example.com/mcp#fragment',
        'https://',
        'http://localhost:8000/mcp#fragment',
        'http://user:password@127.0.0.1:8000/mcp',
    ):
        try:
            li.MCPClient(url)
        except li.IntegrationError:
            continue
        raise AssertionError(url)
    li.MCPClient('https://example.com/mcp')
    li.MCPClient('http://localhost:8000/mcp')
    li.MCPClient('http://127.0.0.1:8000/mcp')
    li.MCPClient('http://[::1]:8000/mcp')


def test_mcp_rejects_private_and_non_public_https_targets():
    blocked = (
        "https://localhost/mcp",
        "https://LOCALHOST./mcp",
        "https://service.local/mcp",
        "https://service.internal/mcp",
        "https://service.lan/mcp",
        "https://service.home.arpa/mcp",
        "https://metadata.google.internal/mcp",
        "https://127.0.0.1/mcp",
        "https://127.1/mcp",
        "https://2130706433/mcp",
        "https://0x7f000001/mcp",
        "https://10.0.0.1/mcp",
        "https://172.16.0.10/mcp",
        "https://192.168.1.10/mcp",
        "https://169.254.169.254/latest/meta-data/",
        "https://100.64.0.1/mcp",
        "https://[::1]/mcp",
        "https://[fc00::1]/mcp",
        "https://[fe80::1]/mcp",
        "https://[::ffff:127.0.0.1]/mcp",
    )
    for url in blocked:
        try:
            li.MCPClient(url)
        except li.IntegrationError:
            continue
        raise AssertionError(f"private/non-public MCP target was accepted: {url}")

    # Public DNS names and globally routable IP literals remain valid.
    li.MCPClient("https://mcp.example.com/mcp")
    li.MCPClient("https://mcp.example.test/mcp")
    li.MCPClient("https://8.8.8.8/mcp")
    # Exact loopback HTTP endpoints remain available for local MCP servers/tests.
    li.MCPClient("http://[::1]:8000/mcp")

def test_hub_status_reflects_keys_and_oauth_limits():
    rows = {r['name']: r for r in li.IntegrationHub(env={}).status()}
    assert rows['github']['state'] == 'missing_key'
    assert rows['context7']['state'] == 'ready'
    assert rows['graphify']['state'] == 'missing_key'
    assert rows['figma']['state'] == 'unsupported'
    rows = {r['name']: r for r in li.IntegrationHub(env={'GITHUB_TOKEN': 't', 'GRAPHIFY_API_KEY': 'k'}).status()}
    assert rows['github']['state'] == 'ready' and rows['graphify']['state'] == 'ready'


def test_agent_tool_specs_follow_configuration_and_mark_mcp_as_costly():
    names = lambda hub: {s['name']: s for s in hub.tool_specs()}  # noqa: E731
    bare = names(li.IntegrationHub(env={}))
    assert 'github_repo' not in bare and bare['mcp_call']['risk'] == 'costly' and bare['mcp_call']['always_confirm']
    assert bare['mcp_call']['permission'] == 'network'
    assert bare['mcp_list_tools']['risk'] == 'costly'
    assert bare['mcp_list_tools']['always_confirm'] is True
    assert bare['mcp_list_tools']['permission'] == 'network'
    full = names(li.IntegrationHub(env={'GITHUB_TOKEN': 't'}))
    assert {'github_repo', 'github_issues', 'github_list_dir', 'github_read_file'} <= set(full)
    assert all(full[n]['risk'] == 'read' for n in full if n.startswith('github_'))
    out = bare['mcp_call']['fn']({'server': 'figma', 'tool': 'x'})
    assert out.startswith('تعذر التنفيذ')
    assert 'figma' not in bare['mcp_call']['description']  # OAuth-only servers are not offered to the agent


def test_oauth_mcp_tools_are_hidden_until_a_session_is_saved(monkeypatch):
    hub = li.IntegrationHub(env={})
    hub.specs["slack"] = {
        "name": "slack",
        "label": "Slack OAuth",
        "kind": "mcp",
        "url": "https://mcp.slack.com/mcp",
        "key_env": "",
        "key_optional": False,
        "oauth": {"enabled": True, "scope": "channels:history"},
        "help": "OAuth setup",
    }
    monkeypatch.setattr(
        hub,
        "oauth_status",
        lambda _name: {"enabled": True, "session_saved": False, "client_configured": True},
    )
    before = hub.tool_specs()
    assert not any(
        spec["name"] in {"mcp_list_tools", "mcp_call"}
        and "slack" in spec["description"]
        for spec in before
    )

    monkeypatch.setattr(
        hub,
        "oauth_status",
        lambda _name: {"enabled": True, "session_saved": True, "client_configured": True},
    )
    after = hub.tool_specs()
    mcp_specs = {
        spec["name"]: spec for spec in after
        if spec["name"] in {"mcp_list_tools", "mcp_call"}
    }
    assert set(mcp_specs) == {"mcp_list_tools", "mcp_call"}
    assert all("slack" in spec["description"] for spec in mcp_specs.values())
    assert all(spec["always_confirm"] is True for spec in mcp_specs.values())
    hub.close()


def test_hub_disconnect_removes_oauth_store_when_client_was_not_cached(tmp_path):
    import asyncio
    from mcp.shared.auth import OAuthToken
    from luna_oauth import MCPTokenStorage

    server_url = "https://mcp.slack.com/mcp"
    env = {"XDG_CONFIG_HOME": str(tmp_path / "config")}
    config = tmp_path / "integrations.json"
    config.write_text(
        json.dumps({
            "servers": [{
                "name": "slack",
                "label": "Slack OAuth",
                "url": server_url,
                "key_env": "",
                "oauth_enabled": True,
                "oauth_auth_method": "none",
            }]
        }),
        encoding="utf-8",
    )
    store = MCPTokenStorage("slack", server_url, env=env)
    asyncio.run(store.set_tokens(OAuthToken(
        access_token="token-for-disconnect",
        refresh_token="refresh-for-disconnect",
        expires_in=3600,
    )))
    assert store.has_saved_session() is True

    hub = li.IntegrationHub(env=env, custom_path=config)
    try:
        assert "slack" not in hub._mcp
        assert hub.oauth_status("slack")["session_saved"] is True
        hub.clear_oauth_credentials("slack")
        assert store.path.exists() is False
        assert hub.oauth_status("slack")["session_saved"] is False
    finally:
        hub.close()


def test_custom_servers_file_is_validated(tmp_path=None):
    import tempfile
    folder = Path(tempfile.mkdtemp())
    path = folder / 'integrations.json'
    path.write_text(json.dumps({'servers': [{'name': 'My Docs', 'url': 'https://docs.example.com/mcp', 'key_env': 'MY_KEY'},
                                            {'name': 'evil', 'url': 'http://evil.example.com/mcp'},
                                            {'name': 'embedded', 'url': 'https://user:pass@example.com/mcp'},
                                            {'name': 'bad-env', 'url': 'https://docs.example.com/mcp', 'key_env': '../SECRET'},
                                            {'name': 'github', 'url': 'https://x.example.com/mcp'},
                                            {
                                                'name': 'slack',
                                                'url': 'https://mcp.slack.com/mcp',
                                                'oauth_enabled': True,
                                                'oauth_client_id_env': 'VEIO_SLACK_OAUTH_CLIENT_ID',
                                                'oauth_client_secret_env': 'VEIO_SLACK_OAUTH_CLIENT_SECRET',
                                                'oauth_auth_method': 'client_secret_post',
                                                'oauth_scope': 'channels:read channels:history',
                                            },
                                            {
                                                'name': 'bad-oauth',
                                                'url': 'https://mcp.example.com/mcp',
                                                'oauth_enabled': True,
                                                'oauth_client_secret_env': 'VEIO_SECRET',
                                                'oauth_auth_method': 'client_secret_post',
                                            },
                                            None]}), encoding='utf-8')
    servers = li.load_custom_servers(path)
    assert list(servers) == ['mydocs', 'slack']
    assert servers['slack']['oauth']['enabled'] is True
    assert servers['slack']['oauth']['token_endpoint_auth_method'] == 'client_secret_post'
    assert servers['slack']['oauth']['scope'] == 'channels:read channels:history'
    assert li.load_custom_servers(folder / 'missing.json') == {}


def test_mcp_client_never_follows_redirects_from_loopback_or_remote_servers():
    class RedirectSession:
        def __init__(self):
            self.calls = []

        def post(self, url, data=None, headers=None, timeout=None, allow_redirects=True):
            self.calls.append({"url": url, "allow_redirects": allow_redirects})
            return FakeResponse(302, {}, text="", headers={"Location": "https://remote.example.com/mcp"})

    session = RedirectSession()
    client = li.MCPClient("http://127.0.0.1:8765/mcp", session=session)
    try:
        client.list_tools()
    except li.IntegrationError as exc:
        assert "تحويل" in str(exc)
    else:
        raise AssertionError("MCP redirects must fail closed")
    assert session.calls == [{
        "url": "http://127.0.0.1:8765/mcp",
        "allow_redirects": False,
    }]



def test_integration_hub_binds_one_shared_capability_runtime_and_exposes_tools():
    from loky_skills import SkillRegistry

    hub = li.IntegrationHub(env={}, custom_path=ROOT / "integrations.json")
    skills = SkillRegistry(builtin_roots=(ROOT / "skills",))
    memory = object()

    class FakeOrchestrator:
        def run_agent(self, role, task, context):
            return f"{role}:{task}"
        def council(self, task, context, roles=None):
            return {"task": task, "roles": roles or []}

    orchestrator = FakeOrchestrator()
    hub.bind_skill_registry(skills)
    hub.bind_semantic_memory(memory)
    hub.bind_agent_orchestrator(orchestrator)

    assert hub._capability_runtime._skill_registry is skills
    assert hub._capability_runtime._semantic_memory is memory
    assert hub._capability_runtime._agent_orchestrator is orchestrator
    rows = {row["name"]: row for row in hub.status()}
    assert rows["agno"]["kind"] == "capability"
    assert "qwencleo_asr" in rows and "voicetut_tts" in rows

    specs = {item["name"]: item for item in hub.tool_specs()}
    assert "luna_capability_status" in specs
    assert {"search_luna_memory", "save_luna_memory",
            "delegate_luna_specialist", "run_luna_agent_council"} <= set(specs)
    hub.close()


def test_capability_records_are_not_misreported_as_remote_ready_connections():
    hub = li.IntegrationHub(env={})
    rows = {row["name"]: row for row in hub.status()}
    assert rows["agno"]["kind"] == "capability"
    assert rows["agno"]["state"] == "adapted"
    with pytest.raises(li.IntegrationError, match="سجل حالة محلي"):
        hub.test("agno")
    hub.close()

def test_windows_mcp_rejects_userinfo_and_fragment():
    for url in (
        "http://user:pass@127.0.0.1:8765/mcp",
        "http://127.0.0.1:8765/mcp#fragment",
        "https://localhost:8765/mcp#fragment",
    ):
        spec = li.windows_mcp_spec({
            li.WINDOWS_MCP_ENV_ENABLED: "1",
            li.WINDOWS_MCP_ENV_URL: url,
        })
        assert spec is not None and spec["url"] == ""


def test_main_wires_integrations_safely():
    from main_source import main_source as _main_source
    main = _main_source()
    WORKERS_SRC = (Path(__file__).resolve().parents[1] / 'modules' / 'workers' / 'background.py').read_text(encoding='utf-8')
    # أدوات الوكيل مستخرجة إلى modules/services/agent_tools.py (المرحلة الثالثة).
    AGENT_TOOLS_SRC = (Path(__file__).resolve().parents[1] / 'modules' / 'services' / 'agent_tools.py').read_text(encoding='utf-8')
    assert "INTEGRATIONS = IntegrationHub(custom_path=BASE_DIR / 'integrations.json')" in main
    assert 'if not privacy_local:' in AGENT_TOOLS_SRC and 'INTEGRATIONS.tool_specs()' in AGENT_TOOLS_SRC
    assert 'def open_integrations_center' in main and 'QObject' in main.split('from PySide6.QtCore import', 1)[1].split('\n', 1)[0]
    assert 'def _grant_agent_permission' in main
    assert 'grant_permission=_grant_agent_permission' in WORKERS_SRC
    assert "permission=spec.get('permission', '')" in AGENT_TOOLS_SRC
    assert 'GITHUB_TOKEN' in (ROOT / '.env.example').read_text(encoding='utf-8')


def test_browser_agent_status_and_tool_registration_are_optional(monkeypatch):
    monkeypatch.setattr(li, "_playwright_available", lambda: False)
    hub = li.IntegrationHub(env={})
    status = {row["name"]: row for row in hub.status()}
    assert status["browser_agent"]["state"] == "needs_setup"
    assert "python -m playwright install chromium" in status["browser_agent"]["detail"]
    assert not any(
        spec["name"].startswith("browser_") for spec in hub.tool_specs()
    )


def test_browser_agent_tools_use_luna_central_permission_contract(monkeypatch):
    monkeypatch.setattr(li, "_playwright_available", lambda: True)
    hub = li.IntegrationHub(env={})
    specs = {
        spec["name"]: spec
        for spec in hub.tool_specs()
        if spec["name"].startswith("browser_")
    }
    assert set(specs) == {
        "browser_open_page",
        "browser_inspect_page",
        "browser_collect_lectures",
        "browser_scan_course",
        "browser_click_element",
        "browser_type_text",
        "browser_reload_page",
        "browser_go_back",
        "browser_go_forward",
        "browser_extract_article",
        "browser_extract_structured_data",
        "browser_list_tabs",
        "browser_switch_tab",
        "browser_new_tab",
        "browser_close_tab",
        "browser_scroll",
        "browser_press_key",
        "browser_screenshot",
    }
    assert all(spec["permission"] == "browser" for spec in specs.values())
    assert all(spec["risk"] == "costly" for spec in specs.values())
    assert all(spec["always_confirm"] is True for spec in specs.values())
    hub.close()


def test_windows_ui_inspector_status_and_local_tool_specs(monkeypatch):
    monkeypatch.setattr(li, "_windows_uia_available", lambda: False)
    hub = li.IntegrationHub(env={})
    status = {row["name"]: row for row in hub.status()}
    assert status["windows_ui_inspector"]["state"] in {"needs_setup", "unsupported"}
    if status["windows_ui_inspector"]["state"] == "needs_setup":
        assert "pywinauto" in status["windows_ui_inspector"]["detail"]
    assert not any(spec["name"].startswith("windows_ui_") for spec in hub.tool_specs())

    monkeypatch.setattr(li, "_windows_uia_available", lambda: True)
    specs = {
        spec["name"]: spec
        for spec in hub.tool_specs()
        if spec["name"].startswith("windows_ui_")
    }
    assert set(specs) == {"windows_ui_list", "windows_ui_inspect"}
    assert all(spec["permission"] == "privacy_read" for spec in specs.values())
    assert all(spec["always_confirm"] is True for spec in specs.values())
    assert all(spec["local_only"] is True for spec in specs.values())
    hub.close()


def test_main_keeps_only_local_integrations_in_privacy_mode():
    main = (ROOT / "main.py").read_text(encoding="utf-8")
    agent_tools_src = (Path(__file__).resolve().parents[1] / 'modules' / 'services' / 'agent_tools.py').read_text(encoding='utf-8')
    assert "if privacy_local and not spec.get('local_only', False):" in agent_tools_src
    normalized_main = " ".join(main.split())
    assert '"shell", "browser", "privacy_read"' in normalized_main


def test_integration_hub_consumes_one_use_central_approval_before_mcp_io(monkeypatch):
    import luna_gate
    from modules.foundation.permissions import PermissionManager
    from modules.integration.gates import ExecutionGate

    approvals = PermissionManager()
    gate = ExecutionGate(approvals)
    monkeypatch.setattr(luna_gate, "_gate", gate)
    session_calls = []

    class Session:
        def post(self, url, data=None, headers=None, timeout=None, allow_redirects=True):
            payload = json.loads(data)
            session_calls.append((payload.get("method"), allow_redirects))
            if "id" not in payload:
                return FakeResponse(202, {}, text="")
            if payload["method"] == "initialize":
                result = {"protocolVersion": li.MCP_PROTOCOL_VERSION, "capabilities": {}}
                return FakeResponse(200, {"jsonrpc": "2.0", "id": payload["id"], "result": result},
                                    headers={"Mcp-Session-Id": "s1"})
            if payload["method"] == "tools/list":
                result = {"tools": [{"name": "click", "inputSchema": {"properties": {}}}]}
            else:
                result = {"content": [{"type": "text", "text": "ok"}]}
            return FakeResponse(200, {"jsonrpc": "2.0", "id": payload["id"], "result": result})

    hub = li.IntegrationHub(env={
        li.WINDOWS_MCP_ENV_ENABLED: "1",
        li.WINDOWS_MCP_ENV_URL: "http://127.0.0.1:8765/mcp",
    }, session=Session())

    # Simulate the exact one-use grants created after direct user confirmation.
    approvals.approvals.grant(
        "network", "MCP server windows_mcp: tools/list",
        scope="once", bind_description=True,
    )
    client = hub.mcp("windows_mcp")
    assert client.list_tools()[0]["name"] == "click"
    assert not approvals.approvals.has_valid_approval("network")

    # A separate operation needs a separate matching one-use grant.
    approvals.approvals.grant(
        "network", "MCP server windows_mcp: tools/call:click",
        scope="once", bind_description=True,
    )
    assert client.call_tool("click", {}) == "ok"
    assert not approvals.approvals.has_valid_approval("network")
    assert [method for method, _ in session_calls] == [
        "initialize", "notifications/initialized", "tools/list", "tools/call"
    ]
    assert all(allow_redirects is False for _, allow_redirects in session_calls)


def test_integration_hub_denied_central_approval_opens_no_mcp_transport(monkeypatch):
    import luna_gate
    from modules.foundation.permissions import PermissionManager
    from modules.integration.gates import ExecutionGate

    # A configured central gate with no matching one-use grant must deny before HTTP.
    monkeypatch.setattr(luna_gate, "_gate", ExecutionGate(PermissionManager()))

    class Session:
        def __init__(self):
            self.calls = []
        def post(self, *args, **kwargs):
            self.calls.append((args, kwargs))
            return FakeResponse(200, {"jsonrpc": "2.0", "id": 1, "result": {}})

    session = Session()
    hub = li.IntegrationHub(env={
        li.WINDOWS_MCP_ENV_ENABLED: "1",
        li.WINDOWS_MCP_ENV_URL: "http://127.0.0.1:8765/mcp",
    }, session=session)
    client = hub.mcp("windows_mcp")
    try:
        client.list_tools()
    except li.IntegrationError as exc:
        assert "بوابة الشبكة المركزية" in str(exc)
    else:
        raise AssertionError("MCP must fail closed when the central gate has no matching grant")
    assert session.calls == []

def test_mcp_authorization_accepts_only_well_formed_payload_digests(monkeypatch):
    import types

    calls = []
    fake_gate = types.SimpleNamespace(
        require=lambda *args, **kwargs: calls.append((args, kwargs))
    )
    monkeypatch.setitem(sys.modules, "luna_gate", fake_gate)

    digest = "a" * 64
    li.IntegrationHub._authorize_mcp_operation(
        "oauth_server", f"tools/call:search:arguments_sha256={digest}"
    )
    assert len(calls) == 1
    assert calls[0][0][0:2] == (
        "network",
        f"MCP server oauth_server: tools/call:search:arguments_sha256={digest}",
    )

    for malformed in (
        "tools/call:search:arguments_sha256=not-a-digest",
        "tools/call::arguments_sha256=" + digest,
        "tools/call:search:arguments_sha256=" + "a" * 63,
        "tools/call:" + "x" * 256 + ":arguments_sha256=" + "a" * 64,
    ):
        with pytest.raises(li.IntegrationError, match="غير مدعومة"):
            li.IntegrationHub._authorize_mcp_operation("oauth_server", malformed)
    assert len(calls) == 1

