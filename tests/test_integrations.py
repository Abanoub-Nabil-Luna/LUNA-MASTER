import base64
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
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


class _MCPHandler(BaseHTTPRequestHandler):
    sse = False
    seen = []

    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        _MCPHandler.seen.append((body.get('method'), self.headers.get('Mcp-Session-Id'), self.headers.get('Authorization')))
        if self.headers.get('Authorization') == 'Bearer bad':
            self.send_response(401); self.end_headers(); return
        if 'id' not in body:
            self.send_response(202); self.end_headers(); return
        method = body['method']
        if method == 'initialize':
            result = {'protocolVersion': li.MCP_PROTOCOL_VERSION, 'capabilities': {}}
        elif method == 'tools/list':
            result = {'tools': [{'name': 'echo', 'description': 'd', 'inputSchema': {'properties': {'text': {}}}}]}
        else:
            args = body['params']['arguments']
            if body['params']['name'] == 'boom':
                result = {'isError': True, 'content': [{'type': 'text', 'text': 'failed'}]}
            else:
                result = {'content': [{'type': 'text', 'text': 'echo:' + str(args.get('text'))}]}
        message = json.dumps({'jsonrpc': '2.0', 'id': body['id'], 'result': result})
        self.send_response(200)
        self.send_header('Mcp-Session-Id', 'sess-1')
        if _MCPHandler.sse:
            self.send_header('Content-Type', 'text/event-stream'); self.end_headers()
            self.wfile.write(('event: message\ndata: ' + message + '\n\n').encode())
        else:
            self.send_header('Content-Type', 'application/json'); self.end_headers()
            self.wfile.write(message.encode())


def _serve():
    server = HTTPServer(('127.0.0.1', 0), _MCPHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, 'http://127.0.0.1:%d/mcp' % server.server_address[1]


def test_mcp_client_json_and_sse_roundtrip_with_session_id():
    server, url = _serve()
    try:
        for sse in (False, True):
            _MCPHandler.sse, _MCPHandler.seen = sse, []
            client = li.MCPClient(url, {'Authorization': 'Bearer ok'})
            assert client.list_tools()[0]['name'] == 'echo'
            assert client.call_tool('echo', {'text': 'hi'}) == 'echo:hi'
            methods = [m for m, _, _ in _MCPHandler.seen]
            assert methods == ['initialize', 'notifications/initialized', 'tools/list', 'tools/call']
            assert _MCPHandler.seen[-1][1] == 'sess-1'
        try:
            client.call_tool('boom', {})
        except li.IntegrationError as exc:
            assert 'failed' in str(exc)
        else:
            raise AssertionError('isError not raised')
        try:
            li.MCPClient(url, {'Authorization': 'Bearer bad'}).list_tools()
        except li.IntegrationError as exc:
            assert '401' in str(exc) and 'bad' not in str(exc).replace('bad ', '')
    finally:
        server.shutdown()


def test_mcp_requires_https_except_localhost():
    for url in ('http://example.com/mcp', 'ftp://x/y', 'example.com'):
        try:
            li.MCPClient(url)
        except li.IntegrationError:
            continue
        raise AssertionError(url)
    li.MCPClient('https://example.com/mcp')
    li.MCPClient('http://localhost:8000/mcp')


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
    full = names(li.IntegrationHub(env={'GITHUB_TOKEN': 't'}))
    assert {'github_repo', 'github_issues', 'github_list_dir', 'github_read_file'} <= set(full)
    assert all(full[n]['risk'] == 'read' for n in full if n.startswith('github_'))
    out = bare['mcp_call']['fn']({'server': 'figma', 'tool': 'x'})
    assert out.startswith('تعذر التنفيذ')
    assert 'figma' not in bare['mcp_call']['description']  # OAuth-only servers are not offered to the agent


def test_custom_servers_file_is_validated(tmp_path=None):
    import tempfile
    folder = Path(tempfile.mkdtemp())
    path = folder / 'integrations.json'
    path.write_text(json.dumps({'servers': [{'name': 'My Docs', 'url': 'https://docs.example.com/mcp', 'key_env': 'MY_KEY'},
                                            {'name': 'evil', 'url': 'http://evil.example.com/mcp'},
                                            {'name': 'github', 'url': 'https://x.example.com/mcp'}]}), encoding='utf-8')
    servers = li.load_custom_servers(path)
    assert list(servers) == ['mydocs']
    assert li.load_custom_servers(folder / 'missing.json') == {}


def test_main_wires_integrations_safely():
    main = (ROOT / 'main.py').read_text(encoding='utf-8')
    assert "INTEGRATIONS = IntegrationHub(custom_path=BASE_DIR / 'integrations.json')" in main
    assert 'if not privacy_local:' in main and 'INTEGRATIONS.tool_specs()' in main
    assert 'def open_integrations_center' in main and 'QObject' in main.split('from PySide6.QtCore import', 1)[1].split('\n', 1)[0]
    assert 'GITHUB_TOKEN' in (ROOT / '.env.example').read_text(encoding='utf-8')
