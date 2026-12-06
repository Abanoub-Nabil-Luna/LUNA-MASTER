"""LUNA integrations: GitHub (REST, read-only) and MCP servers (Context7, Graphify, Figma, custom).

Pure Python (needs only ``requests``); no Qt. Nothing here runs at start-up and
nothing touches the network until a method is called, so a missing key or an
offline machine never blocks LUNA.

Safety rules (enforced in code):
  * credentials come only from environment variables / .env, never from files in the repo;
  * tokens are never printed, logged or returned in error text;
  * GitHub access is read-only; MCP calls are exposed as *costly* agent tools, which always need a live yes/no;
  * remote servers must use https (http is accepted only for localhost, for tests);
  * everything a remote service returns is treated as DATA by the agent loop, and is size-limited;
  * Windows MCP (D-06/2) is fully disabled by default: it appears only with an explicit
    owner opt-in (env), accepts localhost URLs only, and every call keeps the live
    one-use central approval. It is a community prerelease component (Phase 2, S31) —
    enabling it remains the owner's decision, never LUNA's.
"""
from __future__ import annotations

import base64
import ipaddress
import json
import os
import re
import socket
from pathlib import Path
from typing import Any, Callable
from urllib.parse import quote, urlparse

MAX_OUTPUT_CHARS = 6000
MCP_PROTOCOL_VERSION = '2025-03-26'
REPO_RE = re.compile(r'^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$')
GITHUB_API = 'https://api.github.com'


class IntegrationError(RuntimeError):
    """User-facing integration failure (never contains credentials)."""


def _clip(text: str, limit: int = MAX_OUTPUT_CHARS) -> str:
    text = str(text)
    return text if len(text) <= limit else text[:limit] + '\n[... تم اقتطاع الناتج ...]'


def _scrub(text: str, secrets: list[str]) -> str:
    for secret in secrets:
        if secret:
            text = text.replace(secret, '***')
    return text


def _default_session():
    import requests  # imported lazily: only needed when a call is actually made
    return requests.Session()


def _validate_mcp_url(url: str) -> str:
    """Validate an MCP endpoint without following redirects or accepting URL credentials."""
    raw = str(url or "").strip()
    if not raw or any(ord(ch) < 32 for ch in raw):
        raise IntegrationError("عنوان خادم MCP غير صالح.")
    parsed = urlparse(raw)
    host = (parsed.hostname or "").rstrip(".").lower()
    if parsed.scheme not in ("http", "https") or not host:
        raise IntegrationError("عنوان خادم MCP يجب أن يكون http/https صالحًا.")
    if parsed.username is not None or parsed.password is not None or parsed.fragment:
        raise IntegrationError("بيانات الدخول ومقاطع #fragment داخل عنوان MCP غير مسموحة.")
    try:
        parsed.port
    except ValueError:
        raise IntegrationError("منفذ خادم MCP غير صالح.") from None

    loopback_names = {"localhost", "127.0.0.1", "::1"}
    is_loopback_name = host in loopback_names
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        ip = None

    # Legacy numeric host forms such as 127.1, 2130706433, and 0x7f000001
    # may resolve to loopback despite not being accepted by ipaddress directly.
    numeric_host = bool(re.fullmatch(r"(?:[0-9]+(?:\.[0-9]+){0,3}|0x[0-9a-f]+)", host, re.I))
    if numeric_host and ip is None:
        try:
            resolved = {
                ipaddress.ip_address(item[4][0])
                for item in socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80),
                                               type=socket.SOCK_STREAM)
            }
        except (OSError, ValueError):
            raise IntegrationError("عنوان IP الرقمي في MCP غير صالح أو غير قابل للتحقق.") from None
        if not resolved or any(not address.is_global for address in resolved):
            raise IntegrationError("عنوان MCP الرقمي لا يجوز أن يستهدف IP خاصًا أو محليًا.")
    else:
        resolved = {ip} if ip is not None else set()

    if parsed.scheme == "http":
        if not is_loopback_name or (ip is not None and not ip.is_loopback):
            raise IntegrationError("خادم MCP عبر HTTP مسموح على loopback فقط.")
    else:
        if is_loopback_name or host.endswith((".local", ".internal", ".lan", ".localhost", ".home.arpa")):
            raise IntegrationError("خادم MCP البعيد لا يجوز أن يستهدف شبكة محلية.")
        if ip is not None and not ip.is_global:
            raise IntegrationError("عنوان MCP لا يجوز أن يستهدف IP خاصًا أو محليًا.")
    return raw


# --------------------------------------------------------------------------- GitHub
class GitHubClient:
    """Small read-only GitHub REST client."""

    def __init__(self, token: str = '', session=None, timeout: int = 20, api: str = GITHUB_API):
        self.token = (token or '').strip()
        self.session = session
        self.timeout = timeout
        self.api = api.rstrip('/')

    def _headers(self) -> dict:
        headers = {'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28',
                   'User-Agent': 'LUNA-Assistant'}
        if self.token:
            headers['Authorization'] = 'Bearer ' + self.token
        return headers

    def _get(self, path: str, params: dict | None = None) -> Any:
        if self.session is None:
            self.session = _default_session()
        try:
            response = self.session.get(self.api + path, headers=self._headers(), params=params or {}, timeout=self.timeout)
        except Exception as exc:  # network errors
            raise IntegrationError(_scrub('تعذر الاتصال بـ GitHub: %s' % type(exc).__name__, [self.token])) from None
        status = getattr(response, 'status_code', 0)
        if status == 401:
            raise IntegrationError('GitHub رفض المفتاح (401). تحقق من GITHUB_TOKEN في ملف .env.')
        if status == 403:
            raise IntegrationError('GitHub رفض الطلب (403): صلاحية غير كافية أو تجاوز حد الطلبات.')
        if status == 404:
            raise IntegrationError('غير موجود على GitHub (404): تأكد من اسم المستودع أو المسار، وأن المفتاح يملك صلاحية الوصول.')
        if status >= 400:
            raise IntegrationError('خطأ من GitHub (%s).' % status)
        return response.json()

    @staticmethod
    def check_repo(repo: str) -> str:
        repo = (repo or '').strip()
        if not REPO_RE.match(repo) or any(part in ('.', '..') for part in repo.split('/')):
            raise IntegrationError('اسم المستودع يجب أن يكون بالشكل owner/name.')
        return repo

    def whoami(self) -> str:
        return str(self._get('/user').get('login', ''))

    def list_repos(self, limit: int = 20) -> list[dict]:
        data = self._get('/user/repos', {'per_page': max(1, min(int(limit), 50)), 'sort': 'updated'})
        return [{'full_name': r.get('full_name'), 'private': r.get('private'),
                 'description': r.get('description') or '', 'updated': r.get('updated_at')} for r in data]

    def repo_info(self, repo: str) -> dict:
        r = self._get('/repos/' + self.check_repo(repo))
        return {'full_name': r.get('full_name'), 'description': r.get('description') or '',
                'default_branch': r.get('default_branch'), 'language': r.get('language'),
                'stars': r.get('stargazers_count'), 'open_issues': r.get('open_issues_count'),
                'private': r.get('private'), 'updated': r.get('updated_at')}

    def list_issues(self, repo: str, state: str = 'open', limit: int = 15) -> list[dict]:
        state = state if state in ('open', 'closed', 'all') else 'open'
        data = self._get('/repos/%s/issues' % self.check_repo(repo), {'state': state, 'per_page': max(1, min(int(limit), 50))})
        return [{'number': i.get('number'), 'title': i.get('title'), 'state': i.get('state'),
                 'is_pull_request': 'pull_request' in i, 'author': (i.get('user') or {}).get('login'),
                 'url': i.get('html_url')} for i in data]

    def list_dir(self, repo: str, path: str = '', ref: str = '') -> list[dict]:
        data = self._get('/repos/%s/contents/%s' % (self.check_repo(repo), quote(path.strip('/'))), {'ref': ref} if ref else None)
        if isinstance(data, dict):
            data = [data]
        return [{'name': e.get('name'), 'type': e.get('type'), 'size': e.get('size'), 'path': e.get('path')} for e in data]

    def read_file(self, repo: str, path: str, ref: str = '') -> str:
        if not path or '..' in path.split('/'):
            raise IntegrationError('مسار الملف غير صالح.')
        data = self._get('/repos/%s/contents/%s' % (self.check_repo(repo), quote(path.strip('/'))), {'ref': ref} if ref else None)
        if isinstance(data, list):
            raise IntegrationError('المسار مجلد وليس ملفاً؛ استخدم عرض المجلد.')
        if data.get('encoding') != 'base64' or 'content' not in data:
            raise IntegrationError('تعذر قراءة محتوى هذا الملف (كبير جداً أو غير نصي).')
        raw = base64.b64decode(data['content'])
        if b'\x00' in raw[:2000]:
            raise IntegrationError('الملف ثنائي وليس نصاً.')
        return raw.decode('utf-8', errors='replace')


# --------------------------------------------------------------------------- MCP
class MCPClient:
    """Minimal MCP client over Streamable HTTP (JSON-RPC 2.0 via POST)."""

    def __init__(self, url: str, headers: dict | None = None, session=None, timeout: int = 25,
                 secrets: list[str] | None = None, authorize: Callable[[str], None] | None = None):
        self.url = _validate_mcp_url(url)
        self.headers = dict(headers or {})
        self.session = session
        self.timeout = timeout
        self.secrets = [s for s in (secrets or []) if s]
        self.authorize = authorize
        self._id = 0
        self._session_id = ''
        self._ready = False

    def _require_operation_approval(self, operation: str) -> None:
        """Consume one central approval for one high-level MCP operation."""
        if not callable(self.authorize):
            raise IntegrationError("تم رفض عملية MCP: لا يوجد رابط موافقة مركزي.")
        try:
            self.authorize(operation)
        except Exception as exc:
            raise IntegrationError(
                "تم رفض عملية MCP بواسطة بوابة الشبكة المركزية (%s)." % type(exc).__name__
            ) from None

    def _post(self, payload: dict, expect_reply: bool = True):
        if self.session is None:
            self.session = _default_session()
        headers = {'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream', **self.headers}
        if self._session_id:
            headers['Mcp-Session-Id'] = self._session_id
        try:
            # MCP endpoints must not redirect: a localhost endpoint must never
            # bounce this client to a remote machine and receive local tool traffic.
            response = self.session.post(
                self.url, data=json.dumps(payload), headers=headers,
                timeout=self.timeout, allow_redirects=False,
            )
        except Exception as exc:
            raise IntegrationError(_scrub('تعذر الاتصال بخادم MCP: %s' % type(exc).__name__, self.secrets)) from None
        status = getattr(response, 'status_code', 0)
        if 300 <= status < 400:
            raise IntegrationError('خادم MCP أعاد تحويلًا؛ التحويلات غير مسموحة، اضبط العنوان النهائي مباشرة.')
        if status in (401, 403):
            raise IntegrationError('خادم MCP رفض الوصول (%s). تحقق من المفتاح أو أن الخدمة تتطلب تسجيل دخول OAuth.' % status)
        if status >= 400:
            raise IntegrationError('خطأ من خادم MCP (%s).' % status)
        sid = getattr(response, 'headers', {}).get('Mcp-Session-Id') or getattr(response, 'headers', {}).get('mcp-session-id')
        if sid:
            self._session_id = sid
        if not expect_reply:
            return None
        return self._parse(response, payload.get('id'))

    @staticmethod
    def _parse(response, request_id):
        ctype = (getattr(response, 'headers', {}).get('Content-Type') or '').lower()
        text = response.text
        messages = []
        if 'text/event-stream' in ctype:
            for block in text.split('\n\n'):
                data = '\n'.join(line[5:].strip() for line in block.splitlines() if line.startswith('data:'))
                if data:
                    try:
                        messages.append(json.loads(data))
                    except ValueError:
                        continue
        else:
            try:
                body = json.loads(text)
            except ValueError:
                raise IntegrationError('رد غير مفهوم من خادم MCP.') from None
            messages = body if isinstance(body, list) else [body]
        for message in messages:
            if isinstance(message, dict) and message.get('id') == request_id:
                if 'error' in message:
                    raise IntegrationError('خطأ MCP: %s' % str((message['error'] or {}).get('message', 'غير معروف'))[:300])
                return message.get('result')
        raise IntegrationError('لم يصل رد MCP المطلوب.')

    def _rpc(self, method: str, params: dict | None = None):
        self._id += 1
        return self._post({'jsonrpc': '2.0', 'id': self._id, 'method': method, 'params': params or {}})

    def _initialize_transport(self) -> dict:
        result = self._rpc('initialize', {'protocolVersion': MCP_PROTOCOL_VERSION, 'capabilities': {},
                                          'clientInfo': {'name': 'LUNA', 'version': '1.0'}})
        self._post({'jsonrpc': '2.0', 'method': 'notifications/initialized'}, expect_reply=False)
        self._ready = True
        return result or {}

    def initialize(self) -> dict:
        self._require_operation_approval("initialize")
        return self._initialize_transport()

    def list_tools(self) -> list[dict]:
        self._require_operation_approval("tools/list")
        if not self._ready:
            self._initialize_transport()
        return (self._rpc('tools/list') or {}).get('tools', [])

    def call_tool(self, name: str, arguments: dict | None = None) -> str:
        tool_name = str(name or "").strip()
        if not tool_name or len(tool_name) > 256 or any(ord(ch) < 32 for ch in tool_name):
            raise IntegrationError("اسم أداة MCP غير صالح.")
        self._require_operation_approval("tools/call:" + tool_name)
        if not self._ready:
            self._initialize_transport()
        result = self._rpc('tools/call', {'name': tool_name, 'arguments': arguments or {}}) or {}
        parts = [c.get('text', '') for c in result.get('content', []) if isinstance(c, dict) and c.get('type') == 'text']
        text = '\n'.join(p for p in parts if p) or json.dumps(result.get('structuredContent', result), ensure_ascii=False)
        if result.get('isError'):
            raise IntegrationError('أداة MCP أعادت خطأ: ' + _clip(text, 400))
        return _clip(text)


# --------------------------------------------------------------------------- registry
PRESETS = {
    'github': {'label': 'GitHub', 'kind': 'github', 'key_env': 'GITHUB_TOKEN',
               'help': 'ضع GITHUB_TOKEN في ملف .env (صلاحية قراءة فقط تكفي).'},
    'context7': {'label': 'Context7 (توثيق المكتبات)', 'kind': 'mcp', 'url': 'https://mcp.context7.com/mcp',
                 'key_env': 'CONTEXT7_API_KEY', 'key_header': 'CONTEXT7_API_KEY', 'key_optional': True,
                 'help': 'يعمل بدون مفتاح بحد طلبات منخفض؛ ضع CONTEXT7_API_KEY لرفع الحد.'},
    'graphify': {'label': 'Graphify (علاقات الكود)', 'kind': 'mcp', 'url': 'https://api.graphify.com/mcp',
                 'key_env': 'GRAPHIFY_API_KEY', 'key_header': 'Authorization', 'key_prefix': 'Bearer ',
                 'help': 'ضع GRAPHIFY_API_KEY في ملف .env.'},
    'figma': {'label': 'Figma', 'kind': 'mcp', 'url': 'https://mcp.figma.com/mcp', 'oauth': True,
              'help': 'خادم Figma يتطلب تسجيل دخول OAuth، وهذا غير مدعوم داخل LUNA حالياً.'},
}


def load_custom_servers(path: Path | str) -> dict:
    """Optional ``integrations.json``: {"servers":[{"name","url","key_env","key_header","key_prefix"}]}."""
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    out = {}
    for item in data.get('servers', []) if isinstance(data, dict) else []:
        if not isinstance(item, dict):
            continue
        name = re.sub(r'[^a-z0-9_]', '', str(item.get('name', '')).lower())
        try:
            url = _validate_mcp_url(str(item.get('url', '')))
        except IntegrationError:
            continue
        key_env = str(item.get('key_env', '') or '').strip()
        key_header = str(item.get('key_header', 'Authorization') or 'Authorization').strip()
        if key_env and not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,127}', key_env):
            continue
        if not re.fullmatch(r"[!#$%&'*+.^_`|~0-9A-Za-z-]{1,128}", key_header):
            continue
        if name and name not in PRESETS:
            out[name] = {'label': str(item.get('label') or name), 'kind': 'mcp', 'url': url,
                         'key_env': key_env, 'key_header': key_header,
                         'key_prefix': str(item.get('key_prefix', 'Bearer '))[:80], 'key_optional': not key_env,
                         'help': 'خادم MCP مخصص من integrations.json.'}
    return out


def _playwright_available() -> bool:
    """Return whether the optional Playwright package is importable."""
    try:
        import importlib.util
        return importlib.util.find_spec("playwright") is not None
    except (ImportError, ModuleNotFoundError, ValueError):
        return False


def _windows_uia_available() -> bool:
    """Return whether read-only Windows UI Automation can be loaded."""
    try:
        from loky_windows_uia import pywinauto_available
        return bool(pywinauto_available())
    except (ImportError, ModuleNotFoundError, ValueError):
        return False


# --------------------------------------------------------------------------- Windows MCP (D-06/2)
# مسار تكامل Windows MCP — **معطّل تمامًا افتراضيًا**. قرار التفعيل قرار مالك
# (D-06/2 معلَّق في سجل القرارات): لا يُسجل خادم ولا يُفتح اتصال ولا يظهر في
# الأدوات إلا بتفعيل صريح عبر متغيري البيئة أدناه في .env. المكوّن نفسه مجتمعي
# في مرحلة إصدار مسبق (prerelease) وفق بحث المرحلة الثانية (S31) — وهذا
# التحذير يبقى ظاهرًا في واجهة التكامل ولا يُخفى عند التفعيل.
WINDOWS_MCP_NAME = 'windows_mcp'
WINDOWS_MCP_ENV_ENABLED = 'LUNA_WINDOWS_MCP_ENABLED'
WINDOWS_MCP_ENV_URL = 'LUNA_WINDOWS_MCP_URL'
WINDOWS_MCP_HELP = ('Windows MCP (جهازك) مجتمعي في مرحلة إصدار مسبق — تفعيله قرارك وحدك: '
                    'ضع في .env السطرين LUNA_WINDOWS_MCP_ENABLED=1 و'
                    'LUNA_WINDOWS_MCP_URL=http://127.0.0.1:PORT/mcp (خادم محلي فقط). '
                    'كل نداء أداة يمر بموافقة مركزية حية مرة-واحدة مربوطة بالعملية.')

# مضيفات محلية مسموح بها حصرًا لمسار Windows MCP — التحكم بالجهاز ليس خدمة سحابية.
WINDOWS_MCP_LOCAL_HOSTS = ('localhost', '127.0.0.1', '::1')


def windows_mcp_spec(env=None) -> dict | None:
    """يُرجع مواصفة windows_mcp فقط عند التفعيل الصريح من المالك، وإلا None.

    - بلا تفعيل: None — لا مواصفة ولا أدوات ولا أي أثر آخر في الواجهة.
    - مفعّل بلا عنوان أو بعنوان غير محلي: مواصفة بلا url بحالة 'misconfigured' —
      تظهر التحذير ولا تفتح أي اتصال ولا تولّد أي أداة (fail-closed).
    """
    env = os.environ if env is None else env
    if str(env.get(WINDOWS_MCP_ENV_ENABLED, '')).strip().lower() not in ('1', 'true', 'yes', 'on'):
        return None
    url = str(env.get(WINDOWS_MCP_ENV_URL, '')).strip()
    try:
        parsed = urlparse(url)
        parsed.port
        local = (
            parsed.scheme in ('http', 'https')
            and parsed.hostname in WINDOWS_MCP_LOCAL_HOSTS
            and parsed.username is None and parsed.password is None
            and not parsed.fragment
            and bool(parsed.path)
        )
    except ValueError:
        local = False
    spec = {'label': 'Windows MCP (جهازك — prerelease)', 'kind': 'mcp', 'url': '',
            'key_env': '', 'key_optional': True, 'local_only': True, 'help': WINDOWS_MCP_HELP}
    if local:
        spec['url'] = url
    return spec


class IntegrationHub:
    """Single entry point used by the UI and the agent."""

    def __init__(self, env=None, session=None, custom_path: Path | str | None = None):
        self.env = os.environ if env is None else env
        self.session = session
        self.specs = dict(PRESETS)
        if custom_path:
            self.specs.update(load_custom_servers(custom_path))
        windows = windows_mcp_spec(self.env)
        if windows:
            self.specs[WINDOWS_MCP_NAME] = windows
        self._mcp: dict[str, MCPClient] = {}
        self._browser_agent = None
        self._windows_ui_inspector = None

    def _key(self, name: str) -> str:
        return (self.env.get(self.specs[name].get('key_env', ''), '') or '').strip()

    def status(self) -> list[dict]:
        rows = []
        for name, spec in self.specs.items():
            if spec.get('oauth'):
                state, detail = 'unsupported', spec['help']
            elif spec['kind'] == 'mcp' and not spec.get('url'):
                # مفعّل بلا عنوان صالح (أو بعنوان غير محلي) — fail-closed ولا اتصال.
                state, detail = 'misconfigured', spec['help']
            elif self._key(name) or spec.get('key_optional'):
                state = 'ready'
                if spec.get('local_only'):
                    # تحذير prerelease يبقى ظاهرًا حتى بعد التفعيل — لا يُخفى.
                    detail = 'جاهز — مكوّن مجتمعي مسبق الإصدار (prerelease)؛ التفعيل مسؤولية المالك وحدك.'
                else:
                    detail = 'جاهز للاستخدام' + ('' if self._key(name) else ' (بدون مفتاح)')
            else:
                state, detail = 'missing_key', spec['help']
            rows.append({'name': name, 'label': spec['label'], 'kind': spec['kind'], 'state': state, 'detail': detail})

        if _playwright_available():
            rows.append({
                'name': 'browser_agent',
                'label': 'متصفح LUNA المعزول',
                'kind': 'local',
                'state': 'ready',
                'detail': 'Playwright مثبت. يتم استخدام ملف متصفح منفصل، ويلزم تثبيت Chromium أو وجود Chrome/Edge على الجهاز.',
            })
        else:
            rows.append({
                'name': 'browser_agent',
                'label': 'متصفح LUNA المعزول',
                'kind': 'local',
                'state': 'needs_setup',
                'detail': 'ثبّت Playwright من requirements-optional.txt ثم شغّل: python -m playwright install chromium',
            })

        if _windows_uia_available():
            uia_state = 'ready'
            uia_detail = 'فحص عناصر Windows UIA للقراءة فقط متاح. لا ينقر أو يكتب ولا يقرأ قيم الحقول.'
        elif os.name == 'nt':
            uia_state = 'needs_setup'
            uia_detail = 'ثبّت pywinauto من requirements-optional.txt لتفعيل فحص Windows UIA للقراءة فقط.'
        else:
            uia_state = 'unsupported'
            uia_detail = 'فحص Windows UIA متاح على Windows فقط.'
        rows.append({
            'name': 'windows_ui_inspector',
            'label': 'فاحص واجهة Windows (قراءة فقط)',
            'kind': 'local',
            'state': uia_state,
            'detail': uia_detail,
        })
        return rows

    def github(self) -> GitHubClient:
        if not self._key('github'):
            raise IntegrationError(self.specs['github']['help'])
        return GitHubClient(self._key('github'), self.session)

    def mcp(self, name: str) -> MCPClient:
        spec = self.specs.get(name)
        if not spec or spec['kind'] != 'mcp':
            raise IntegrationError('خادم MCP غير معروف: %s' % name)
        if spec.get('oauth'):
            raise IntegrationError(spec['help'])
        if not spec.get('url'):
            raise IntegrationError('هذا الخادم مفعّل لكن عنوانه غير مضبوط أو غير محلي — راجع: ' + spec['help'])
        if spec.get('local_only') and urlparse(spec['url']).hostname not in WINDOWS_MCP_LOCAL_HOSTS:
            # دفاع عميق: مسار Windows MCP محلي حصرًا حتى لو عُدّلت المواصفة لاحقًا.
            raise IntegrationError('Windows MCP يعمل على جهازك فقط — العنوان يجب أن يكون localhost.')
        if name not in self._mcp:
            key = self._key(name)
            if not key and not spec.get('key_optional'):
                raise IntegrationError(spec['help'])
            headers = {spec['key_header']: spec.get('key_prefix', '') + key} if key and spec.get('key_header') else {}
            self._mcp[name] = MCPClient(
                spec['url'], headers, self.session, secrets=[key],
                authorize=lambda operation, server=name: self._authorize_mcp_operation(server, operation),
            )
        return self._mcp[name]

    @staticmethod
    def _authorize_mcp_operation(server: str, operation: str) -> None:
        """Consume the exact one-use network grant issued by ToolAgent or the UI."""
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,40}", str(server or "")):
            raise IntegrationError("اسم خادم MCP غير صالح.")
        if operation not in ("initialize", "tools/list") and not (
            operation.startswith("tools/call:")
            and 1 <= len(operation[len("tools/call:"):]) <= 256
            and not any(ord(ch) < 32 for ch in operation)
        ):
            raise IntegrationError("عملية MCP غير مدعومة.")
        detail = f"MCP server {server}: {operation}"
        try:
            import luna_gate
            luna_gate.require("network", detail, origin="agent")
        except Exception as exc:
            raise IntegrationError(
                "تم رفض عملية MCP بواسطة بوابة الشبكة المركزية (%s)." % type(exc).__name__
            ) from None

    @staticmethod
    def _authorize_browser_tool(tool_name: str, description: str) -> None:
        """Consume the exact one-use browser grant at effect time."""
        try:
            import luna_gate
            from loky_agent_loop import central_permission_description
            detail = central_permission_description(tool_name, description)
            luna_gate.require("browser", detail, origin="agent")
        except Exception as exc:
            raise IntegrationError(
                "تم رفض عملية المتصفح بواسطة بوابة الصلاحيات المركزية (%s)." % type(exc).__name__
            ) from None

    @staticmethod
    def _authorize_windows_ui_tool(tool_name: str, description: str) -> None:
        """Consume the exact one-use local privacy-read grant at effect time."""
        try:
            import luna_gate
            from loky_agent_loop import central_permission_description
            detail = central_permission_description(tool_name, description)
            luna_gate.require("privacy_read", detail, origin="agent")
        except Exception as exc:
            raise IntegrationError(
                "تم رفض فحص واجهة Windows بواسطة بوابة الخصوصية المركزية (%s)." % type(exc).__name__
            ) from None

    def test(self, name: str) -> str:
        """Live connection test used by the UI's "test" button."""
        spec = self.specs.get(name)
        if not spec:
            raise IntegrationError('تكامل غير معروف.')
        if spec['kind'] == 'github':
            return 'متصل بحساب GitHub: ' + self.github().whoami()
        tools = self.mcp(name).list_tools()
        return 'متصل. عدد الأدوات المتاحة: %d' % len(tools)

    # ---------------------------------------------------------------- agent tools
    def tool_specs(self) -> list[dict]:
        """Plain dicts (name, description, params, fn, risk, always_confirm) the app wraps into agent Tools."""
        def guarded(fn: Callable[[dict], str]) -> Callable[[dict], str]:
            def run(args: dict) -> str:
                try:
                    return _clip(fn(args))
                except IntegrationError as exc:
                    return 'تعذر التنفيذ: %s' % exc
            return run

        specs: list[dict] = []
        if self._key('github'):
            specs += [
                {'name': 'github_repo', 'description': 'GitHub: info about one repository (read-only).',
                 'params': {'repo': 'owner/name'}, 'risk': 'read', 'always_confirm': False,
                 'fn': guarded(lambda a: json.dumps(self.github().repo_info(str(a.get('repo', ''))), ensure_ascii=False, indent=1))},
                {'name': 'github_issues', 'description': 'GitHub: list issues and pull requests of a repository (read-only).',
                 'params': {'repo': 'owner/name', 'state': 'open|closed|all'}, 'risk': 'read', 'always_confirm': False,
                 'fn': guarded(lambda a: json.dumps(self.github().list_issues(str(a.get('repo', '')), str(a.get('state', 'open'))), ensure_ascii=False, indent=1))},
                {'name': 'github_list_dir', 'description': 'GitHub: list files of a folder in a repository (read-only).',
                 'params': {'repo': 'owner/name', 'path': 'folder, default root'}, 'risk': 'read', 'always_confirm': False,
                 'fn': guarded(lambda a: json.dumps(self.github().list_dir(str(a.get('repo', '')), str(a.get('path', ''))), ensure_ascii=False, indent=1))},
                {'name': 'github_read_file', 'description': 'GitHub: read one text file from a repository (read-only).',
                 'params': {'repo': 'owner/name', 'path': 'file path', 'ref': 'optional branch or tag'}, 'risk': 'read', 'always_confirm': False,
                 'fn': guarded(lambda a: self.github().read_file(str(a.get('repo', '')), str(a.get('path', '')), str(a.get('ref', ''))))},
            ]
        usable = [n for n, s in self.specs.items()
                  if s['kind'] == 'mcp' and not s.get('oauth') and s.get('url')
                  and (self._key(n) or s.get('key_optional'))]
        if usable:
            names = ', '.join(usable)
            specs += [
                {'name': 'mcp_list_tools', 'description': 'MCP: list the tools of a server with their input schemas. Servers: ' + names,
                 'params': {'server': 'server name'}, 'risk': 'costly', 'always_confirm': True,
                 'permission': 'network',
                 'fn': guarded(lambda a: json.dumps([{'name': t.get('name'), 'description': (t.get('description') or '')[:200],
                                                       'input': t.get('inputSchema', {}).get('properties', {})}
                                                      for t in self.mcp(str(a.get('server', ''))).list_tools()], ensure_ascii=False))},
                {'name': 'mcp_call', 'description': 'MCP: call one tool of a server. Use mcp_list_tools first to see its arguments. Servers: ' + names,
                 'params': {'server': 'server name', 'tool': 'tool name', 'arguments': 'JSON object text'}, 'risk': 'costly', 'always_confirm': True,
                 'permission': 'network',
                 'fn': guarded(lambda a: self.mcp(str(a.get('server', ''))).call_tool(str(a.get('tool', '')), _json_args(a.get('arguments'))))},
            ]

        if _windows_uia_available():
            if self._windows_ui_inspector is None:
                try:
                    from loky_windows_uia import LUNAWindowsUIInspector
                    self._windows_ui_inspector = LUNAWindowsUIInspector(
                        authorize=self._authorize_windows_ui_tool
                    )
                except Exception as exc:
                    raise IntegrationError(
                        "تعذر تهيئة فاحص Windows UIA (%s)." % type(exc).__name__
                    ) from None
            specs.extend(self._windows_ui_inspector.tool_specs())

        if _playwright_available():
            if self._browser_agent is None:
                try:
                    from loky_browser_agent import LUNABrowserAgent
                    self._browser_agent = LUNABrowserAgent(
                        authorize=self._authorize_browser_tool
                    )
                except Exception as exc:
                    raise IntegrationError(
                        "تعذر تهيئة متصفح LUNA (%s)." % type(exc).__name__
                    ) from None
            specs.extend(self._browser_agent.tool_specs())

        return specs

    def close(self) -> None:
        """Release MCP connections and cached local adapter workers."""
        for client in list(self._mcp.values()):
            try:
                close = getattr(client, "close", None)
                if callable(close):
                    close()
            except Exception:
                pass
        self._mcp.clear()
        if self._browser_agent is not None:
            try:
                self._browser_agent.close()
            except Exception:
                pass
            self._browser_agent = None
        self._windows_ui_inspector = None


def _json_args(value) -> dict:
    if isinstance(value, dict):
        return value
    if not value:
        return {}
    try:
        parsed = json.loads(str(value))
    except ValueError:
        raise IntegrationError('arguments يجب أن يكون JSON صالحاً.') from None
    if not isinstance(parsed, dict):
        raise IntegrationError('arguments يجب أن يكون كائن JSON.')
    return parsed
