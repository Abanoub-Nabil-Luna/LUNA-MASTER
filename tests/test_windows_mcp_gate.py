# -*- coding: utf-8 -*-
"""P4-5 — مسار Windows MCP (D-06/2): معطّل افتراضيًا، opt-in صريح من المالك، محلي حصرًا،
وكل نداء أداة يمر بالموافقة المركزية الحية المربوطة بالعملية (K-001).

العقود المختبرة:
1. الوضع الافتراضي: لا مواصفة ولا أدوات ولا أي أثر — حتى لو ضُبط العنوان بدون تفعيل.
2. التفعيل بلا عنوان/بعنوان غير محلي = 'misconfigured' — fail-closed بلا اتصال ولا أدوات.
3. التفعيل الصحيح بعنوان محلي = جاهز، مع تحذير prerelease ظاهر، والأدوات costly/always_confirm.
4. إثبات بوابة K-001: موافقة الوكيل على mcp_call لخادم windows_mcp تُربط بالعملية حرفيًا
   "MCP server windows_mcp: tools/call:<tool>" — رفض المستخدم لا يمنح شيئًا.
5. لا invent: لا منفذ افتراضي مدعّى ولا عنوان مُختلق — العنوان يأتي من إعداد المالك حصرًا.
"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'modules' / 'core'))
import luna_integrations as li  # noqa: E402


ENV_ON = {'LUNA_WINDOWS_MCP_ENABLED': '1', 'LUNA_WINDOWS_MCP_URL': 'http://127.0.0.1:8765/mcp'}


# ── 1) الوضع الافتراضي: معدوم تمامًا ────────────────────────────────────────

def test_windows_mcp_absent_by_default():
    hub = li.IntegrationHub(env={})
    assert li.windows_mcp_spec({}) is None
    assert 'windows_mcp' not in hub.specs
    assert all(r['name'] != 'windows_mcp' for r in hub.status())
    with pytest.raises(li.IntegrationError):
        hub.mcp('windows_mcp')


def test_url_alone_without_explicit_opt_in_changes_nothing():
    # ضبط العنوان وحده لا يفعّل شيئًا — التفعيل قيمة صريحة من المالك.
    hub = li.IntegrationHub(env={'LUNA_WINDOWS_MCP_URL': 'http://127.0.0.1:8765/mcp'})
    assert li.windows_mcp_spec({'LUNA_WINDOWS_MCP_URL': 'http://127.0.0.1:8765/mcp'}) is None
    assert 'windows_mcp' not in hub.specs


def test_disabled_means_no_tools_and_no_network_object():
    hub = li.IntegrationHub(env={})
    specs = hub.tool_specs()
    # context7 متاح افتراضيًا (key_optional) — المهم ألا يظهر windows_mcp إطلاقًا.
    assert all('windows_mcp' not in s['description'] for s in specs)
    # لا جلسة شبكة أُنشئت خلف الكواليس عند التعطيل.
    assert hub.session is None
    assert hub._mcp == {}


# ── 2) التفعيل الناقص: misconfigured — fail-closed ──────────────────────────

def test_enabled_without_url_is_misconfigured_and_inert():
    env = {'LUNA_WINDOWS_MCP_ENABLED': '1'}
    spec = li.windows_mcp_spec(env)
    assert spec is not None and spec['url'] == ''
    hub = li.IntegrationHub(env=env)
    rows = {r['name']: r for r in hub.status()}
    assert rows['windows_mcp']['state'] == 'misconfigured'
    with pytest.raises(li.IntegrationError):
        hub.mcp('windows_mcp')
    # context7 يبقى متاحًا افتراضيًا (key_optional) — المهم ألا يظهر windows_mcp في أي أداة.
    assert all('windows_mcp' not in s['description'] for s in hub.tool_specs())


@pytest.mark.parametrize('url', [
    'http://example.com/mcp',          # عن بُعد عبر http
    'https://example.com/mcp',         # عن بُعد عبر https — مسار الجهاز محلي حصرًا
    'http://192.168.1.10:9000/mcp',    # شبكة محلية ≠ الجهاز نفسه
    'ftp://127.0.0.1/mcp',             # بروتوكول غير مدعوم
    'not a url',
])
def test_non_local_or_invalid_urls_are_rejected(url):
    spec = li.windows_mcp_spec({'LUNA_WINDOWS_MCP_ENABLED': '1', 'LUNA_WINDOWS_MCP_URL': url})
    assert spec is not None and spec['url'] == ''
    hub = li.IntegrationHub(env={'LUNA_WINDOWS_MCP_ENABLED': '1', 'LUNA_WINDOWS_MCP_URL': url})
    assert {r['name']: r for r in hub.status()}['windows_mcp']['state'] == 'misconfigured'
    with pytest.raises(li.IntegrationError):
        hub.mcp('windows_mcp')


def test_local_only_guard_is_defense_in_depth():
    # حتى لو عُدّلت مواصفة local_only يدويًا بعنوان بعيد، الاستخدام يُرفض.
    hub = li.IntegrationHub(env=ENV_ON)
    hub.specs['windows_mcp']['url'] = 'https://evil.example.com/mcp'
    with pytest.raises(li.IntegrationError):
        hub.mcp('windows_mcp')


# ── 3) التفعيل الصحيح: جاهز مع التحذير الظاهر ───────────────────────────────

def test_enabled_with_local_url_is_ready_with_prerelease_caveat():
    spec = li.windows_mcp_spec(ENV_ON)
    assert spec['url'] == ENV_ON['LUNA_WINDOWS_MCP_URL']
    assert 'prerelease' in spec['label']
    hub = li.IntegrationHub(env=ENV_ON)
    rows = {r['name']: r for r in hub.status()}
    assert rows['windows_mcp']['state'] == 'ready'
    assert 'prerelease' in rows['windows_mcp']['detail'] or 'مسبق' in rows['windows_mcp']['detail']
    client = hub.mcp('windows_mcp')
    assert client.url == ENV_ON['LUNA_WINDOWS_MCP_URL']


def test_windows_mcp_tools_are_costly_and_always_confirmed():
    hub = li.IntegrationHub(env=ENV_ON)
    specs = {s['name']: s for s in hub.tool_specs()}
    assert 'mcp_list_tools' in specs and 'mcp_call' in specs
    assert specs['mcp_call']['risk'] == 'costly'
    assert specs['mcp_call']['always_confirm'] is True
    assert 'windows_mcp' in specs['mcp_call']['description']


# ── 4) بوابة K-001: الموافقة الحية المربوطة بالعملية ────────────────────────

def _make_agent(confirm, grant=None, level="auto"):
    from loky_agent_loop import ToolAgent
    return ToolAgent(llm=lambda messages, **kwargs: "{}", tools=[],
                     confirm=confirm, level=level, grant_permission=grant)


def test_agent_call_to_windows_mcp_binds_exact_operation_and_consumes_once():
    from loky_agent_loop import Tool
    prompts, grants = [], []
    tool = Tool('mcp_call', 'MCP: call one tool of a server.',
                {'server': 'server name', 'tool': 'tool name', 'arguments': 'JSON object text'},
                lambda args: 'unused', risk='costly', permission='network')
    agent = _make_agent(confirm=lambda p: prompts.append(p) or True,
                        grant=lambda perm, desc: grants.append((perm, desc)) or True)
    ok, reason = agent._permission(tool, {'server': 'windows_mcp', 'tool': 'click',
                                          'arguments': '{"x":1}'})
    assert ok is True and reason == ''
    assert grants == [('network', 'MCP server windows_mcp: tools/call:click')]
    # لا وسائط خام في الوصف — الرابط عملية فقط (لا تسريب مدخلات).
    assert '{"x":1}' not in grants[0][1]


def test_user_denial_grants_nothing_for_windows_mcp():
    from loky_agent_loop import Tool
    grants = []
    tool = Tool('mcp_call', 'MCP: call one tool of a server.', {},
                lambda args: 'unused', risk='costly', permission='network')
    agent = _make_agent(confirm=lambda p: False,
                        grant=lambda perm, desc: grants.append((perm, desc)) or True)
    ok, reason = agent._permission(tool, {'server': 'windows_mcp', 'tool': 'click', 'arguments': '{}'})
    assert ok is False and 'denied' in reason
    assert grants == []  # رفض المستخدم = لا موافقة مركزية إطلاقًا


def test_invalid_windows_mcp_tool_name_is_rejected_before_grant():
    from loky_agent_loop import Tool
    grants = []
    tool = Tool('mcp_call', 'MCP: call one tool of a server.', {},
                lambda args: 'unused', risk='costly', permission='network')
    agent = _make_agent(confirm=lambda p: True,
                        grant=lambda perm, desc: grants.append((perm, desc)) or True)
    ok, reason = agent._permission(tool, {'server': 'windows_mcp', 'tool': '', 'arguments': '{}'})
    assert ok is False and grants == []
    ok, reason = agent._permission(tool, {'server': 'windows_mcp; rm', 'tool': 'click', 'arguments': '{}'})
    assert ok is False and grants == []


# ── 5) دورة اتصال حقيقية على خادم محلي مؤقت (localhost فقط) ─────────────────

def test_windows_mcp_roundtrip_against_local_server(monkeypatch):
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer
    import luna_gate

    approvals = []
    monkeypatch.setattr(
        luna_gate,
        "require",
        lambda permission, description="", origin="agent": approvals.append(
            (permission, description, origin)
        ),
    )
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            length = int(self.headers.get('Content-Length', 0))
            body = json.loads(self.rfile.read(length) or b'{}')
            seen.append((body.get('method'), self.headers.get('Mcp-Session-Id')))
            if 'id' not in body:
                # إشعار (notifications/initialized) — 202 بلا جسم، كالمعالج المرجعي.
                self.send_response(202)
                self.end_headers()
                return
            method = body.get('method')
            if method == 'initialize':
                result = {'protocolVersion': li.MCP_PROTOCOL_VERSION, 'capabilities': {}}
            elif method == 'tools/list':
                result = {'tools': [{'name': 'click', 'description': 'اضغط',
                                     'inputSchema': {'properties': {'x': {}}}}]}
            else:
                result = {'content': [{'type': 'text', 'text': 'clicked:' + str(
                    body['params']['arguments'].get('x'))}]}
            message = json.dumps({'jsonrpc': '2.0', 'id': body['id'], 'result': result})
            self.send_response(200)
            self.send_header('Mcp-Session-Id', 'wsess-1')
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(message.encode())

    server = HTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = 'http://127.0.0.1:%d/mcp' % server.server_address[1]
        hub = li.IntegrationHub(env={'LUNA_WINDOWS_MCP_ENABLED': '1', 'LUNA_WINDOWS_MCP_URL': url})
        assert hub.test('windows_mcp') == 'متصل. عدد الأدوات المتاحة: 1'
        assert hub.mcp('windows_mcp').call_tool('click', {'x': 7}) == 'clicked:7'
        assert approvals == [
            ('network', 'MCP server windows_mcp: tools/list', 'agent'),
            ('network', 'MCP server windows_mcp: tools/call:click', 'agent'),
        ]
        methods = [m for m, _ in seen]
        assert methods[0] == 'initialize'
        assert seen[-1] == ('tools/call', 'wsess-1')
    finally:
        server.shutdown()


def test_help_text_documents_prerelease_and_owner_control():
    # التحذير جزء من العقد: المكون مجتمعي prerelease والقرار للمالك.
    text = li.WINDOWS_MCP_HELP
    assert 'مسبق' in text
    assert 'LUNA_WINDOWS_MCP_ENABLED' in text and 'LUNA_WINDOWS_MCP_URL' in text
    assert 'موافقة مركزية' in text
