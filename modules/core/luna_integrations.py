"""LUNA integrations: GitHub (REST, read-only), Google Calendar (OAuth, read-only), and MCP servers (Context7, Graphify, Figma, custom).

Pure Python (needs only ``requests``); no Qt. Nothing here runs at start-up and
nothing touches the network until a method is called, so a missing key or an
offline machine never blocks LUNA.

Safety rules (enforced in code):
  * credentials come only from environment variables / .env, never from files in the repo;
  * tokens are never printed, logged or returned in error text;
  * GitHub access is read-only; MCP calls are exposed as *costly* agent tools, which always need a live yes/no;
  * remote servers must use https (http is accepted only for localhost, for tests);
  * everything a remote service returns is treated as DATA by the agent loop, and is size-limited.
"""
from __future__ import annotations

import asyncio
import base64
import importlib.util
import ipaddress
import json
import os
import re
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Callable
from urllib.parse import quote, urlparse

MAX_OUTPUT_CHARS = 6000
MAX_MCP_TOOLS = 100
MAX_MCP_SSE_EVENT_BYTES = 1024 * 1024
LOCAL_MCP_HOSTS = {'localhost', '127.0.0.1', '::1'}
NON_PUBLIC_MCP_SUFFIXES = ('.localhost', '.local', '.internal', '.lan', '.home.arpa', '.intranet', '.private')
DNS_HOST_RE = re.compile(r'^(?=.{1,253}$)[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$')
LEGACY_IP_RE = re.compile(r'^(?:0[xX][0-9a-fA-F]+|[0-9]+)(?:\.(?:0[xX][0-9a-fA-F]+|[0-9]+)){0,3}$')
ENV_NAME_RE = re.compile("^[A-Z][A-Z0-9_]{0,63}\\Z")
HTTP_HEADER_NAME_RE = re.compile("[!#$%&'*+.^_`|~0-9A-Za-z-]{1,128}\\Z")
REPO_RE = re.compile("[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\\Z")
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
def _validate_mcp_url(url: str) -> str:
    value = str(url or "").strip()
    if not value or any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise IntegrationError("عنوان خادم MCP غير صالح.")
    try:
        parsed = urlparse(value)
        raw_hostname = (parsed.hostname or "").lower()
        _ = parsed.port
    except ValueError:
        raise IntegrationError("عنوان خادم MCP غير صالح.") from None
    if (
        not raw_hostname
        or raw_hostname.endswith("..")
        or parsed.username is not None
        or parsed.password is not None
        or parsed.fragment
    ):
        raise IntegrationError("عنوان MCP يجب ألا يتضمن بيانات دخول أو fragment.")
    hostname = raw_hostname[:-1] if raw_hostname.endswith(".") else raw_hostname
    scheme = parsed.scheme.lower()
    local_http = scheme == "http" and hostname in LOCAL_MCP_HOSTS
    if scheme == "http" and not local_http:
        raise IntegrationError("خادم MCP البعيد يجب أن يستخدم HTTPS؛ HTTP مسموح على localhost فقط.")
    if scheme != "https" and not local_http:
        raise IntegrationError("خادم MCP البعيد يجب أن يستخدم HTTPS؛ HTTP مسموح على localhost فقط.")

    if scheme == "https":
        try:
            address = ipaddress.ip_address(hostname)
        except ValueError:
            try:
                ascii_hostname = hostname.encode("idna").decode("ascii").lower()
            except UnicodeError:
                raise IntegrationError("اسم مضيف MCP غير صالح.") from None
            is_internal_name = (
                ascii_hostname == "localhost"
                or any(
                    ascii_hostname.endswith(suffix)
                    for suffix in NON_PUBLIC_MCP_SUFFIXES
                )
            )
            # Reject legacy numeric IPv4 spellings (for example 127.1,
            # 2130706433 or 0x7f000001) as well as single-label hostnames.
            if (
                is_internal_name
                or "." not in ascii_hostname
                or LEGACY_IP_RE.fullmatch(ascii_hostname)
                or not DNS_HOST_RE.fullmatch(ascii_hostname)
            ):
                raise IntegrationError(
                    "عنوان MCP عبر HTTPS يجب أن يستخدم اسم مضيف عام، وليس عنوانًا محليًا أو داخليًا."
                )
        else:
            if not address.is_global:
                raise IntegrationError(
                    "عناوين IP الخاصة أو المحلية أو المحجوزة غير مسموح بها لخادم MCP البعيد."
                )
    return value


def _model_payload(value: Any) -> dict:
    if isinstance(value, dict):
        return value
    dump = getattr(value, "model_dump", None)
    if callable(dump):
        try:
            result = dump(mode="json", by_alias=True, exclude_none=True)
            return result if isinstance(result, dict) else {}
        except Exception:
            return {}
    return {}


class MCPClient:
    """LUNA adapter over the official MCP SDK with modern/legacy negotiation."""

    def __init__(
        self,
        url: str,
        headers: dict | None = None,
        timeout: float = 25,
        secrets: list[str] | None = None,
        authorize: Callable[[str], Any] | None = None,
    ):
        self.url = _validate_mcp_url(url)
        self.headers: dict[str, str] = {}
        reserved_headers = {"host", "content-length", "transfer-encoding", "connection"}
        for raw_name, raw_value in dict(headers or {}).items():
            name, value = str(raw_name), str(raw_value)
            if not HTTP_HEADER_NAME_RE.fullmatch(name) or name.lower() in reserved_headers:
                raise IntegrationError("اسم ترويسة HTTP غير صالح لإعداد خادم MCP.")
            if len(value) > 8192 or any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
                raise IntegrationError("قيمة ترويسة HTTP غير صالحة أو أطول من الحد المسموح.")
            self.headers[name] = value
        self.timeout = max(2.0, min(float(timeout), 120.0))
        self.secrets = [str(item) for item in (secrets or []) if item]
        self.authorize = authorize

    def _authorize(self, operation: str) -> None:
        description = f"MCP endpoint operation: {operation}"
        try:
            if self.authorize is None:
                import luna_gate
                luna_gate.require("network", description, origin="agent")
                return
            if self.authorize(operation) is False:
                raise PermissionError("network authorization denied")
        except Exception as exc:
            raise IntegrationError(
                f"تم رفض اتصال MCP بواسطة بوابة صلاحيات الشبكة ({type(exc).__name__})."
            ) from None

    @asynccontextmanager
    async def _build_client(self):
        try:
            import httpx2
            from mcp import Client
            from mcp.client.streamable_http import streamable_http_client
        except ImportError:
            raise IntegrationError("مكتبة MCP الرسمية غير مثبتة؛ ثبّت متطلبات المشروع ثم أعد المحاولة.") from None
        timeout = httpx2.Timeout(
            connect=self.timeout,
            read=max(self.timeout, 90.0),
            write=self.timeout,
            pool=self.timeout,
        )
        async with httpx2.AsyncClient(
            headers=self.headers,
            timeout=timeout,
            follow_redirects=False,
        ) as http_client:
            transport = streamable_http_client(
                self.url,
                http_client=http_client,
                max_sse_event_size=MAX_MCP_SSE_EVENT_BYTES,
            )
            async with Client(
                transport,
                mode="auto",
                read_timeout_seconds=max(self.timeout, 90.0),
            ) as client:
                yield client

    def _run(self, operation: str, callback: Callable[[Any], Any]) -> Any:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            pass
        else:
            raise IntegrationError("استدعاء MCP المتزامن لا يعمل داخل event loop قائم؛ استخدم عاملًا خلفيًا.")
        self._authorize(operation)

        async def execute():
            async with self._build_client() as client:
                return await callback(client)

        try:
            return asyncio.run(execute())
        except IntegrationError:
            raise
        except Exception as exc:
            detail = _scrub(f"{type(exc).__name__}: {exc}", self.secrets)
            raise IntegrationError("تعذر إكمال طلب MCP: " + _clip(detail, 350)) from None

    def list_tools(self) -> list[dict]:
        async def fetch_all(client):
            rows: list[dict] = []
            cursor = None
            for _ in range(10):
                page = await client.list_tools(cursor=cursor)
                page_payload = _model_payload(page)
                page_tools = getattr(page, "tools", None)
                if page_tools is None:
                    page_tools = page_payload.get("tools", [])
                for tool in page_tools or []:
                    item = _model_payload(tool)
                    if item:
                        rows.append(item)
                    if len(rows) >= MAX_MCP_TOOLS:
                        return rows[:MAX_MCP_TOOLS]
                cursor = getattr(page, "next_cursor", None) or page_payload.get("nextCursor")
                if not cursor:
                    break
            return rows[:MAX_MCP_TOOLS]
        return self._run("tools/list", fetch_all)

    def call_tool(self, name: str, arguments: dict | None = None) -> str:
        tool_name = str(name or "").strip()
        if not tool_name or len(tool_name) > 256 or any(ord(ch) < 32 for ch in tool_name):
            raise IntegrationError("اسم أداة MCP غير صالح.")
        if arguments is not None and not isinstance(arguments, dict):
            raise IntegrationError("وسائط أداة MCP يجب أن تكون كائن JSON.")
        params = dict(arguments or {})

        async def invoke(client):
            return await client.call_tool(tool_name, params)

        result = self._run("tools/call:" + tool_name, invoke)
        payload = _model_payload(result)
        parts = [
            str(item.get("text", ""))
            for item in payload.get("content", [])
            if isinstance(item, dict) and item.get("type") == "text" and item.get("text")
        ]
        output = "\n".join(parts)
        if not output:
            structured = payload.get("structuredContent", payload.get("structured_content"))
            output = json.dumps(structured if structured is not None else payload, ensure_ascii=False)
        output = _scrub(output, self.secrets)
        if payload.get("isError", payload.get("is_error", getattr(result, "is_error", False))):
            raise IntegrationError("أداة MCP أعادت خطأ: " + _clip(output, 400))
        return _clip(output)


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
    """Load opt-in MCP endpoints from integrations.json; credentials remain environment-only."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    rows = data.get("servers", []) if isinstance(data, dict) else []
    if not isinstance(rows, list):
        return {}
    out = {}
    for item in rows:
        if not isinstance(item, dict):
            continue
        raw_name = str(item.get("name", "")).strip().lower()
        name = re.sub(r"[^a-z0-9_-]", "", raw_name)
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,39}", name or "") or name in PRESETS:
            continue
        url = str(item.get("url", "")).strip()
        try:
            _validate_mcp_url(url)
        except IntegrationError:
            continue
        key_env = str(item.get("key_env", "")).strip()
        if key_env and not ENV_NAME_RE.fullmatch(key_env):
            continue
        key_header = str(item.get("key_header", "Authorization")).strip()
        key_prefix = str(item.get("key_prefix", "Bearer "))
        if not HTTP_HEADER_NAME_RE.fullmatch(key_header):
            continue
        if len(key_prefix) > 32 or any(ord(ch) < 32 or ord(ch) == 127 for ch in key_prefix):
            continue
        out[name] = {
            "label": str(item.get("label") or name)[:80],
            "kind": "mcp",
            "url": url,
            "key_env": key_env,
            "key_header": key_header,
            "key_prefix": key_prefix,
            "key_optional": not bool(key_env),
            "help": "خادم MCP مخصص من integrations.json.",
        }
    return out

def _playwright_available() -> bool:
    try:
        return importlib.util.find_spec('playwright') is not None
    except (ImportError, ValueError):
        return False


def _windows_uia_available() -> bool:
    if os.name != 'nt':
        return False
    try:
        return importlib.util.find_spec('pywinauto') is not None
    except (ImportError, ValueError):
        return False


class IntegrationHub:
    """Single entry point used by the UI and the agent."""

    def __init__(
        self,
        env=None,
        session=None,
        custom_path: Path | str | None = None,
        network_authorizer: Callable[[str, str], Any] | None = None,
    ):
        self.env = os.environ if env is None else env
        self.session = session
        self.network_authorizer = network_authorizer
        self.specs = dict(PRESETS)
        if custom_path:
            self.specs.update(load_custom_servers(custom_path))
        self._mcp: dict[str, MCPClient] = {}
        self._google_calendar_client = None
        self._browser_agent = None
        self._windows_ui_inspector = None


    def _google_calendar_client_file(self) -> Path | None:
        value = str(self.env.get("LUNA_GOOGLE_OAUTH_CLIENT_FILE", "") or "").strip().strip('"')
        return Path(value).expanduser() if value else None

    def _google_calendar_token_file(self) -> Path:
        value = str(self.env.get("LUNA_GOOGLE_TOKEN_FILE", "") or "").strip().strip('"')
        if value:
            return Path(value).expanduser()
        if os.name == "nt" and self.env.get("LOCALAPPDATA"):
            root = Path(str(self.env.get("LOCALAPPDATA")))
        elif self.env.get("XDG_CONFIG_HOME"):
            root = Path(str(self.env.get("XDG_CONFIG_HOME")))
        else:
            root = Path.home() / ".config"
        return root / "luna-master" / "google_calendar_token.json"

    def google_calendar(self):
        client_file = self._google_calendar_client_file()
        if client_file is None or not client_file.is_file():
            raise IntegrationError(
                "ملف Google OAuth Desktop Client غير مضبوط. اضبط LUNA_GOOGLE_OAUTH_CLIENT_FILE في .env."
            )
        if self._google_calendar_client is None:
            try:
                from luna_google_calendar import GoogleCalendarClient
                self._google_calendar_client = GoogleCalendarClient(
                    client_file,
                    self._google_calendar_token_file(),
                    authorize=self._authorize_google_calendar,
                )
            except Exception as exc:
                raise IntegrationError(
                    f"تعذر تجهيز Google Calendar ({type(exc).__name__})."
                ) from None
        return self._google_calendar_client

    def _authorize_google_calendar(self, operation: str) -> None:
        description = f"Google Calendar: {operation}"
        try:
            if self.network_authorizer is not None:
                result = self.network_authorizer("google_calendar", operation)
                if result is False:
                    raise PermissionError("network authorization denied")
            else:
                import luna_gate
                luna_gate.require("network", description, origin="agent")
        except Exception as exc:
            raise IntegrationError(
                f"تم رفض الوصول إلى Google Calendar ({type(exc).__name__})."
            ) from None

    def _key(self, name: str) -> str:
        return (self.env.get(self.specs[name].get('key_env', ''), '') or '').strip()

    def status(self) -> list[dict]:
        rows = []
        for name, spec in self.specs.items():
            if spec.get('oauth'):
                state, detail = 'unsupported', spec['help']
            elif self._key(name) or spec.get('key_optional'):
                state, detail = 'ready', 'جاهز للاستخدام' + ('' if self._key(name) else ' (بدون مفتاح)')
            else:
                state, detail = 'missing_key', spec['help']
            rows.append({'name': name, 'label': spec['label'], 'kind': spec['kind'], 'state': state, 'detail': detail})
        calendar_file = self._google_calendar_client_file()
        calendar_ready = bool(calendar_file and calendar_file.is_file())
        rows.append({
            "name": "google_calendar",
            "label": "Google Calendar (read-only)",
            "kind": "oauth",
            "state": "ready" if calendar_ready else "needs_setup",
            "detail": (
                "ملف OAuth موجود؛ اختبار الاتصال سيطلب موافقة الشبكة ويفتح Google OAuth عند أول دخول."
                if calendar_ready else
                "أنشئ OAuth Client من نوع Desktop App واضبط LUNA_GOOGLE_OAUTH_CLIENT_FILE في .env."
            ),
        })
        browser_ready = _playwright_available()
        rows.append({
            'name': 'browser_agent',
            'label': 'LUNA Browser Agent (isolated Chromium)',
            'kind': 'local',
            'state': 'ready' if browser_ready else 'needs_setup',
            'detail': (
                'Playwright موجود. يستخدم ملف متصفح منفصلًا عن Chrome الشخصي، وقد يحتاج تثبيت Chromium.'
                if browser_ready else
                'ثبّت Playwright الاختياري ثم نفّذ: python -m playwright install chromium.'
            ),
        })
        uia_available = _windows_uia_available()
        rows.append({
            'name': 'windows_ui_inspector',
            'label': 'Windows UI Automation (read-only)',
            'kind': 'local',
            'state': 'ready' if uia_available else ('needs_setup' if os.name == 'nt' else 'unsupported'),
            'detail': (
                'pywinauto موجود. فحص النوافذ وعناصر UIA للقراءة فقط، بموافقة خصوصية منفصلة.'
                if uia_available else
                'ثبّت pywinauto من requirements-optional.txt على Windows لتفعيل فحص عناصر الواجهة.'
                if os.name == 'nt' else
                'فحص UI Automation متاح على Windows فقط.'
            ),
        })
        return rows

    def github(self) -> GitHubClient:
        if not self._key('github'):
            raise IntegrationError(self.specs['github']['help'])
        return GitHubClient(self._key('github'), self.session)

    def _authorize_browser_tool(self, tool_name: str, description: str) -> None:
        """Require the exact one-use browser approval granted by ToolAgent."""
        try:
            from loky_agent_loop import central_permission_description
            import luna_gate
            detail = central_permission_description(tool_name, description)
            luna_gate.require('browser', detail, origin='agent')
        except Exception as exc:
            raise IntegrationError(
                f'تم رفض إجراء المتصفح بواسطة بوابة الصلاحيات المركزية ({type(exc).__name__}).'
            ) from None

    def _authorize_windows_ui_tool(self, tool_name: str, description: str) -> None:
        """Require a one-use privacy_read approval before inspecting local UI metadata."""
        try:
            from loky_agent_loop import central_permission_description
            import luna_gate
            detail = central_permission_description(tool_name, description)
            luna_gate.require('privacy_read', detail, origin='agent')
        except Exception as exc:
            raise IntegrationError(
                f'تم رفض قراءة واجهة Windows بواسطة بوابة الخصوصية ({type(exc).__name__}).'
            ) from None

    def _authorize_mcp(self, name: str, operation: str) -> None:
        description = f"MCP server {name}: {operation}"
        try:
            if self.network_authorizer is not None:
                result = self.network_authorizer(name, operation)
                if result is False:
                    raise PermissionError("network authorization denied")
            else:
                import luna_gate
                luna_gate.require("network", description, origin="agent")
        except Exception as exc:
            raise IntegrationError(
                f"تم رفض اتصال MCP بخادم {name} بواسطة بوابة صلاحيات الشبكة ({type(exc).__name__})."
            ) from None

    def mcp(self, name: str) -> MCPClient:
        spec = self.specs.get(name)
        if not spec or spec["kind"] != "mcp":
            raise IntegrationError("خادم MCP غير معروف: %s" % name)
        if spec.get("oauth"):
            raise IntegrationError(spec["help"])
        if name not in self._mcp:
            key = self._key(name)
            if not key and not spec.get("key_optional"):
                raise IntegrationError(spec["help"])
            headers = {spec["key_header"]: spec.get("key_prefix", "") + key} if key and spec.get("key_header") else {}
            self._mcp[name] = MCPClient(
                spec["url"],
                headers,
                secrets=[key],
                authorize=lambda operation, server=name: self._authorize_mcp(server, operation),
            )
        return self._mcp[name]


    def test(self, name: str) -> str:
        """Live connection test used by the UI's "test" button."""
        if name == 'windows_ui_inspector':
            if not _windows_uia_available():
                raise IntegrationError(
                    'pywinauto غير مثبت أو النظام ليس Windows. ثبّت requirements-optional.txt على Windows.'
                )
            return 'pywinauto متاح. فحص النافذة سيحتاج موافقة privacy_read مستقلة، ولا ينفذ نقرًا أو كتابة.'
        if name == 'browser_agent':
            if not _playwright_available():
                raise IntegrationError(
                    'Playwright غير مثبت. ثبّت requirements-optional.txt ثم نفّذ: '
                    'python -m playwright install chromium.'
                )
            return (
                'اعتماد Playwright موجود. سيبدأ أول أمر متصفح جلسة Chromium منفصلة '
                'داخل ملف LUNA المحلي؛ لا يتم استخدام ملف Chrome الشخصي.'
            )
        if name == "google_calendar":
            client_file = self._google_calendar_client_file()
            if not str(client_file) or not client_file.is_file():
                raise IntegrationError(
                    "أضف ملف OAuth Desktop Client واضبط LUNA_GOOGLE_OAUTH_CLIENT_FILE أولًا."
                )
            result = self.google_calendar().list_upcoming(days=1, max_results=1)
            return (
                "اتصال Google Calendar ناجح بصلاحية قراءة فقط. "
                f"عدد الأحداث خلال الـ24 ساعة القادمة: {result.get('count', 0)}."
            )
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
                except Exception as exc:
                    return 'تعذر التنفيذ (%s).' % type(exc).__name__
            return run

        specs: list[dict] = []
        calendar_file = self._google_calendar_client_file()
        if calendar_file is not None and calendar_file.is_file():
            specs += [
                {
                    "name": "google_calendar_upcoming",
                    "description": (
                        "Read upcoming events from the user's primary Google Calendar. "
                        "Read-only OAuth scope; requires an explicit user approval before network access."
                    ),
                    "params": {"days": "1-90 days ahead", "max_results": "1-50 events"},
                    "risk": "costly", "always_confirm": True, "permission": "network",
                    "fn": guarded(lambda a: json.dumps(
                        self.google_calendar().list_upcoming(
                            int(a.get("days", 7)), int(a.get("max_results", 10))
                        ), ensure_ascii=False, indent=1
                    )),
                },
                {
                    "name": "google_calendar_range",
                    "description": (
                        "Read events from a specific timezone-aware ISO 8601 date-time range "
                        "in the primary Google Calendar. This tool cannot create or modify events."
                    ),
                    "params": {
                        "start": "ISO 8601 date-time with timezone, e.g. 2026-12-05T09:00:00+02:00",
                        "end": "ISO 8601 date-time with timezone",
                        "max_results": "1-50 events",
                    },
                    "risk": "costly", "always_confirm": True, "permission": "network",
                    "fn": guarded(lambda a: json.dumps(
                        self.google_calendar().list_events(
                            str(a.get("start", "")), str(a.get("end", "")),
                            max_results=int(a.get("max_results", 25)),
                        ), ensure_ascii=False, indent=1
                    )),
                },
            ]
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
                  if s['kind'] == 'mcp' and not s.get('oauth') and (self._key(n) or s.get('key_optional'))]
        if usable:
            names = ', '.join(usable)
            specs += [
                {'name': 'mcp_list_tools', 'description': 'MCP: list the tools of a server with their input schemas. Servers: ' + names,
                 'params': {'server': 'server name'}, 'risk': 'costly', 'always_confirm': True, 'permission': 'network',
                 'fn': guarded(lambda a: json.dumps([{'name': t.get('name'), 'description': (t.get('description') or '')[:200],
                                                       'input': t.get('inputSchema', {}).get('properties', {})}
                                                      for t in self.mcp(str(a.get('server', ''))).list_tools()], ensure_ascii=False))},
                {'name': 'mcp_call', 'description': 'MCP: call one tool of a server. Use mcp_list_tools first to see its arguments. Servers: ' + names,
                 'params': {'server': 'server name', 'tool': 'tool name', 'arguments': 'JSON object text'}, 'risk': 'costly', 'always_confirm': True, 'permission': 'network',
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
                        f'تعذر تهيئة Windows UI Automation ({type(exc).__name__}).'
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
                        f'تعذر تهيئة وكيل المتصفح ({type(exc).__name__}).'
                    ) from None
            specs.extend(self._browser_agent.tool_specs())
        return specs

    def close(self) -> None:
        """Release cached integration sessions and the isolated browser worker."""
        for client in list(self._mcp.values()):
            try:
                close = getattr(client, 'close', None)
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
)
HTTP_HEADER_NAME_RE = re.compile(r"^[!#$%&'*+.^_`|~0-9A-Za-z-]{1,128}$")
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
def _validate_mcp_url(url: str) -> str:
    value = str(url or "").strip()
    if not value or any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise IntegrationError("عنوان خادم MCP غير صالح.")
    try:
        parsed = urlparse(value)
        raw_hostname = (parsed.hostname or "").lower()
        _ = parsed.port
    except ValueError:
        raise IntegrationError("عنوان خادم MCP غير صالح.") from None
    if (
        not raw_hostname
        or raw_hostname.endswith("..")
        or parsed.username is not None
        or parsed.password is not None
        or parsed.fragment
    ):
        raise IntegrationError("عنوان MCP يجب ألا يتضمن بيانات دخول أو fragment.")
    hostname = raw_hostname[:-1] if raw_hostname.endswith(".") else raw_hostname
    scheme = parsed.scheme.lower()
    local_http = scheme == "http" and hostname in LOCAL_MCP_HOSTS
    if scheme == "http" and not local_http:
        raise IntegrationError("خادم MCP البعيد يجب أن يستخدم HTTPS؛ HTTP مسموح على localhost فقط.")
    if scheme != "https" and not local_http:
        raise IntegrationError("خادم MCP البعيد يجب أن يستخدم HTTPS؛ HTTP مسموح على localhost فقط.")

    if scheme == "https":
        try:
            address = ipaddress.ip_address(hostname)
        except ValueError:
            try:
                ascii_hostname = hostname.encode("idna").decode("ascii").lower()
            except UnicodeError:
                raise IntegrationError("اسم مضيف MCP غير صالح.") from None
            is_internal_name = (
                ascii_hostname == "localhost"
                or any(
                    ascii_hostname.endswith(suffix)
                    for suffix in NON_PUBLIC_MCP_SUFFIXES
                )
            )
            # Reject legacy numeric IPv4 spellings (for example 127.1,
            # 2130706433 or 0x7f000001) as well as single-label hostnames.
            if (
                is_internal_name
                or "." not in ascii_hostname
                or LEGACY_IP_RE.fullmatch(ascii_hostname)
                or not DNS_HOST_RE.fullmatch(ascii_hostname)
            ):
                raise IntegrationError(
                    "عنوان MCP عبر HTTPS يجب أن يستخدم اسم مضيف عام، وليس عنوانًا محليًا أو داخليًا."
                )
        else:
            if not address.is_global:
                raise IntegrationError(
                    "عناوين IP الخاصة أو المحلية أو المحجوزة غير مسموح بها لخادم MCP البعيد."
                )
    return value


def _model_payload(value: Any) -> dict:
    if isinstance(value, dict):
        return value
    dump = getattr(value, "model_dump", None)
    if callable(dump):
        try:
            result = dump(mode="json", by_alias=True, exclude_none=True)
            return result if isinstance(result, dict) else {}
        except Exception:
            return {}
    return {}


class MCPClient:
    """LUNA adapter over the official MCP SDK with modern/legacy negotiation."""

    def __init__(
        self,
        url: str,
        headers: dict | None = None,
        timeout: float = 25,
        secrets: list[str] | None = None,
        authorize: Callable[[str], Any] | None = None,
    ):
        self.url = _validate_mcp_url(url)
        self.headers: dict[str, str] = {}
        reserved_headers = {"host", "content-length", "transfer-encoding", "connection"}
        for raw_name, raw_value in dict(headers or {}).items():
            name, value = str(raw_name), str(raw_value)
            if not HTTP_HEADER_NAME_RE.fullmatch(name) or name.lower() in reserved_headers:
                raise IntegrationError("اسم ترويسة HTTP غير صالح لإعداد خادم MCP.")
            if len(value) > 8192 or any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
                raise IntegrationError("قيمة ترويسة HTTP غير صالحة أو أطول من الحد المسموح.")
            self.headers[name] = value
        self.timeout = max(2.0, min(float(timeout), 120.0))
        self.secrets = [str(item) for item in (secrets or []) if item]
        self.authorize = authorize

    def _authorize(self, operation: str) -> None:
        description = f"MCP endpoint operation: {operation}"
        try:
            if self.authorize is None:
                import luna_gate
                luna_gate.require("network", description, origin="agent")
                return
            if self.authorize(operation) is False:
                raise PermissionError("network authorization denied")
        except Exception as exc:
            raise IntegrationError(
                f"تم رفض اتصال MCP بواسطة بوابة صلاحيات الشبكة ({type(exc).__name__})."
            ) from None

    @asynccontextmanager
    async def _build_client(self):
        try:
            import httpx2
            from mcp import Client
            from mcp.client.streamable_http import streamable_http_client
        except ImportError:
            raise IntegrationError("مكتبة MCP الرسمية غير مثبتة؛ ثبّت متطلبات المشروع ثم أعد المحاولة.") from None
        timeout = httpx2.Timeout(
            connect=self.timeout,
            read=max(self.timeout, 90.0),
            write=self.timeout,
            pool=self.timeout,
        )
        async with httpx2.AsyncClient(
            headers=self.headers,
            timeout=timeout,
            follow_redirects=False,
        ) as http_client:
            transport = streamable_http_client(
                self.url,
                http_client=http_client,
                max_sse_event_size=MAX_MCP_SSE_EVENT_BYTES,
            )
            async with Client(
                transport,
                mode="auto",
                read_timeout_seconds=max(self.timeout, 90.0),
            ) as client:
                yield client

    def _run(self, operation: str, callback: Callable[[Any], Any]) -> Any:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            pass
        else:
            raise IntegrationError("استدعاء MCP المتزامن لا يعمل داخل event loop قائم؛ استخدم عاملًا خلفيًا.")
        self._authorize(operation)

        async def execute():
            async with self._build_client() as client:
                return await callback(client)

        try:
            return asyncio.run(execute())
        except IntegrationError:
            raise
        except Exception as exc:
            detail = _scrub(f"{type(exc).__name__}: {exc}", self.secrets)
            raise IntegrationError("تعذر إكمال طلب MCP: " + _clip(detail, 350)) from None

    def list_tools(self) -> list[dict]:
        async def fetch_all(client):
            rows: list[dict] = []
            cursor = None
            for _ in range(10):
                page = await client.list_tools(cursor=cursor)
                page_payload = _model_payload(page)
                page_tools = getattr(page, "tools", None)
                if page_tools is None:
                    page_tools = page_payload.get("tools", [])
                for tool in page_tools or []:
                    item = _model_payload(tool)
                    if item:
                        rows.append(item)
                    if len(rows) >= MAX_MCP_TOOLS:
                        return rows[:MAX_MCP_TOOLS]
                cursor = getattr(page, "next_cursor", None) or page_payload.get("nextCursor")
                if not cursor:
                    break
            return rows[:MAX_MCP_TOOLS]
        return self._run("tools/list", fetch_all)

    def call_tool(self, name: str, arguments: dict | None = None) -> str:
        tool_name = str(name or "").strip()
        if not tool_name or len(tool_name) > 256 or any(ord(ch) < 32 for ch in tool_name):
            raise IntegrationError("اسم أداة MCP غير صالح.")
        if arguments is not None and not isinstance(arguments, dict):
            raise IntegrationError("وسائط أداة MCP يجب أن تكون كائن JSON.")
        params = dict(arguments or {})

        async def invoke(client):
            return await client.call_tool(tool_name, params)

        result = self._run("tools/call:" + tool_name, invoke)
        payload = _model_payload(result)
        parts = [
            str(item.get("text", ""))
            for item in payload.get("content", [])
            if isinstance(item, dict) and item.get("type") == "text" and item.get("text")
        ]
        output = "\n".join(parts)
        if not output:
            structured = payload.get("structuredContent", payload.get("structured_content"))
            output = json.dumps(structured if structured is not None else payload, ensure_ascii=False)
        output = _scrub(output, self.secrets)
        if payload.get("isError", payload.get("is_error", getattr(result, "is_error", False))):
            raise IntegrationError("أداة MCP أعادت خطأ: " + _clip(output, 400))
        return _clip(output)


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
    """Load opt-in MCP endpoints from integrations.json; credentials remain environment-only."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    rows = data.get("servers", []) if isinstance(data, dict) else []
    if not isinstance(rows, list):
        return {}
    out = {}
    for item in rows:
        if not isinstance(item, dict):
            continue
        raw_name = str(item.get("name", "")).strip().lower()
        name = re.sub(r"[^a-z0-9_-]", "", raw_name)
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,39}", name or "") or name in PRESETS:
            continue
        url = str(item.get("url", "")).strip()
        try:
            _validate_mcp_url(url)
        except IntegrationError:
            continue
        key_env = str(item.get("key_env", "")).strip()
        if key_env and not ENV_NAME_RE.fullmatch(key_env):
            continue
        key_header = str(item.get("key_header", "Authorization")).strip()
        key_prefix = str(item.get("key_prefix", "Bearer "))
        if not HTTP_HEADER_NAME_RE.fullmatch(key_header):
            continue
        if len(key_prefix) > 32 or any(ord(ch) < 32 or ord(ch) == 127 for ch in key_prefix):
            continue
        out[name] = {
            "label": str(item.get("label") or name)[:80],
            "kind": "mcp",
            "url": url,
            "key_env": key_env,
            "key_header": key_header,
            "key_prefix": key_prefix,
            "key_optional": not bool(key_env),
            "help": "خادم MCP مخصص من integrations.json.",
        }
    return out

def _playwright_available() -> bool:
    try:
        return importlib.util.find_spec('playwright') is not None
    except (ImportError, ValueError):
        return False


class IntegrationHub:
    """Single entry point used by the UI and the agent."""

    def __init__(
        self,
        env=None,
        session=None,
        custom_path: Path | str | None = None,
        network_authorizer: Callable[[str, str], Any] | None = None,
    ):
        self.env = os.environ if env is None else env
        self.session = session
        self.network_authorizer = network_authorizer
        self.specs = dict(PRESETS)
        if custom_path:
            self.specs.update(load_custom_servers(custom_path))
        self._mcp: dict[str, MCPClient] = {}
        self._google_calendar_client = None
        self._browser_agent = None


    def _google_calendar_client_file(self) -> Path | None:
        value = str(self.env.get("LUNA_GOOGLE_OAUTH_CLIENT_FILE", "") or "").strip().strip('"')
        return Path(value).expanduser() if value else None

    def _google_calendar_token_file(self) -> Path:
        value = str(self.env.get("LUNA_GOOGLE_TOKEN_FILE", "") or "").strip().strip('"')
        if value:
            return Path(value).expanduser()
        if os.name == "nt" and self.env.get("LOCALAPPDATA"):
            root = Path(str(self.env.get("LOCALAPPDATA")))
        elif self.env.get("XDG_CONFIG_HOME"):
            root = Path(str(self.env.get("XDG_CONFIG_HOME")))
        else:
            root = Path.home() / ".config"
        return root / "luna-master" / "google_calendar_token.json"

    def google_calendar(self):
        client_file = self._google_calendar_client_file()
        if client_file is None or not client_file.is_file():
            raise IntegrationError(
                "ملف Google OAuth Desktop Client غير مضبوط. اضبط LUNA_GOOGLE_OAUTH_CLIENT_FILE في .env."
            )
        if self._google_calendar_client is None:
            try:
                from luna_google_calendar import GoogleCalendarClient
                self._google_calendar_client = GoogleCalendarClient(
                    client_file,
                    self._google_calendar_token_file(),
                    authorize=self._authorize_google_calendar,
                )
            except Exception as exc:
                raise IntegrationError(
                    f"تعذر تجهيز Google Calendar ({type(exc).__name__})."
                ) from None
        return self._google_calendar_client

    def _authorize_google_calendar(self, operation: str) -> None:
        description = f"Google Calendar: {operation}"
        try:
            if self.network_authorizer is not None:
                result = self.network_authorizer("google_calendar", operation)
                if result is False:
                    raise PermissionError("network authorization denied")
            else:
                import luna_gate
                luna_gate.require("network", description, origin="agent")
        except Exception as exc:
            raise IntegrationError(
                f"تم رفض الوصول إلى Google Calendar ({type(exc).__name__})."
            ) from None

    def _key(self, name: str) -> str:
        return (self.env.get(self.specs[name].get('key_env', ''), '') or '').strip()

    def status(self) -> list[dict]:
        rows = []
        for name, spec in self.specs.items():
            if spec.get('oauth'):
                state, detail = 'unsupported', spec['help']
            elif self._key(name) or spec.get('key_optional'):
                state, detail = 'ready', 'جاهز للاستخدام' + ('' if self._key(name) else ' (بدون مفتاح)')
            else:
                state, detail = 'missing_key', spec['help']
            rows.append({'name': name, 'label': spec['label'], 'kind': spec['kind'], 'state': state, 'detail': detail})
        calendar_file = self._google_calendar_client_file()
        calendar_ready = bool(calendar_file and calendar_file.is_file())
        rows.append({
            "name": "google_calendar",
            "label": "Google Calendar (read-only)",
            "kind": "oauth",
            "state": "ready" if calendar_ready else "needs_setup",
            "detail": (
                "ملف OAuth موجود؛ اختبار الاتصال سيطلب موافقة الشبكة ويفتح Google OAuth عند أول دخول."
                if calendar_ready else
                "أنشئ OAuth Client من نوع Desktop App واضبط LUNA_GOOGLE_OAUTH_CLIENT_FILE في .env."
            ),
        })
        browser_ready = _playwright_available()
        rows.append({
            'name': 'browser_agent',
            'label': 'LUNA Browser Agent (isolated Chromium)',
            'kind': 'local',
            'state': 'ready' if browser_ready else 'needs_setup',
            'detail': (
                'Playwright موجود. يستخدم ملف متصفح منفصلًا عن Chrome الشخصي، وقد يحتاج تثبيت Chromium.'
                if browser_ready else
                'ثبّت Playwright الاختياري ثم نفّذ: python -m playwright install chromium.'
            ),
        })
        return rows

    def github(self) -> GitHubClient:
        if not self._key('github'):
            raise IntegrationError(self.specs['github']['help'])
        return GitHubClient(self._key('github'), self.session)

    def _authorize_browser_tool(self, tool_name: str, description: str) -> None:
        """Require the exact one-use browser approval granted by ToolAgent."""
        try:
            from loky_agent_loop import central_permission_description
            import luna_gate
            detail = central_permission_description(tool_name, description)
            luna_gate.require('browser', detail, origin='agent')
        except Exception as exc:
            raise IntegrationError(
                f'تم رفض إجراء المتصفح بواسطة بوابة الصلاحيات المركزية ({type(exc).__name__}).'
            ) from None

    def _authorize_mcp(self, name: str, operation: str) -> None:
        description = f"MCP server {name}: {operation}"
        try:
            if self.network_authorizer is not None:
                result = self.network_authorizer(name, operation)
                if result is False:
                    raise PermissionError("network authorization denied")
            else:
                import luna_gate
                luna_gate.require("network", description, origin="agent")
        except Exception as exc:
            raise IntegrationError(
                f"تم رفض اتصال MCP بخادم {name} بواسطة بوابة صلاحيات الشبكة ({type(exc).__name__})."
            ) from None

    def mcp(self, name: str) -> MCPClient:
        spec = self.specs.get(name)
        if not spec or spec["kind"] != "mcp":
            raise IntegrationError("خادم MCP غير معروف: %s" % name)
        if spec.get("oauth"):
            raise IntegrationError(spec["help"])
        if name not in self._mcp:
            key = self._key(name)
            if not key and not spec.get("key_optional"):
                raise IntegrationError(spec["help"])
            headers = {spec["key_header"]: spec.get("key_prefix", "") + key} if key and spec.get("key_header") else {}
            self._mcp[name] = MCPClient(
                spec["url"],
                headers,
                secrets=[key],
                authorize=lambda operation, server=name: self._authorize_mcp(server, operation),
            )
        return self._mcp[name]


    def test(self, name: str) -> str:
        """Live connection test used by the UI's "test" button."""
        if name == 'browser_agent':
            if not _playwright_available():
                raise IntegrationError(
                    'Playwright غير مثبت. ثبّت requirements-optional.txt ثم نفّذ: '
                    'python -m playwright install chromium.'
                )
            return (
                'اعتماد Playwright موجود. سيبدأ أول أمر متصفح جلسة Chromium منفصلة '
                'داخل ملف LUNA المحلي؛ لا يتم استخدام ملف Chrome الشخصي.'
            )
        if name == "google_calendar":
            client_file = self._google_calendar_client_file()
            if not str(client_file) or not client_file.is_file():
                raise IntegrationError(
                    "أضف ملف OAuth Desktop Client واضبط LUNA_GOOGLE_OAUTH_CLIENT_FILE أولًا."
                )
            result = self.google_calendar().list_upcoming(days=1, max_results=1)
            return (
                "اتصال Google Calendar ناجح بصلاحية قراءة فقط. "
                f"عدد الأحداث خلال الـ24 ساعة القادمة: {result.get('count', 0)}."
            )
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
                except Exception as exc:
                    return 'تعذر التنفيذ (%s).' % type(exc).__name__
            return run

        specs: list[dict] = []
        calendar_file = self._google_calendar_client_file()
        if calendar_file is not None and calendar_file.is_file():
            specs += [
                {
                    "name": "google_calendar_upcoming",
                    "description": (
                        "Read upcoming events from the user's primary Google Calendar. "
                        "Read-only OAuth scope; requires an explicit user approval before network access."
                    ),
                    "params": {"days": "1-90 days ahead", "max_results": "1-50 events"},
                    "risk": "costly", "always_confirm": True, "permission": "network",
                    "fn": guarded(lambda a: json.dumps(
                        self.google_calendar().list_upcoming(
                            int(a.get("days", 7)), int(a.get("max_results", 10))
                        ), ensure_ascii=False, indent=1
                    )),
                },
                {
                    "name": "google_calendar_range",
                    "description": (
                        "Read events from a specific timezone-aware ISO 8601 date-time range "
                        "in the primary Google Calendar. This tool cannot create or modify events."
                    ),
                    "params": {
                        "start": "ISO 8601 date-time with timezone, e.g. 2026-12-05T09:00:00+02:00",
                        "end": "ISO 8601 date-time with timezone",
                        "max_results": "1-50 events",
                    },
                    "risk": "costly", "always_confirm": True, "permission": "network",
                    "fn": guarded(lambda a: json.dumps(
                        self.google_calendar().list_events(
                            str(a.get("start", "")), str(a.get("end", "")),
                            max_results=int(a.get("max_results", 25)),
                        ), ensure_ascii=False, indent=1
                    )),
                },
            ]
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
                  if s['kind'] == 'mcp' and not s.get('oauth') and (self._key(n) or s.get('key_optional'))]
        if usable:
            names = ', '.join(usable)
            specs += [
                {'name': 'mcp_list_tools', 'description': 'MCP: list the tools of a server with their input schemas. Servers: ' + names,
                 'params': {'server': 'server name'}, 'risk': 'costly', 'always_confirm': True, 'permission': 'network',
                 'fn': guarded(lambda a: json.dumps([{'name': t.get('name'), 'description': (t.get('description') or '')[:200],
                                                       'input': t.get('inputSchema', {}).get('properties', {})}
                                                      for t in self.mcp(str(a.get('server', ''))).list_tools()], ensure_ascii=False))},
                {'name': 'mcp_call', 'description': 'MCP: call one tool of a server. Use mcp_list_tools first to see its arguments. Servers: ' + names,
                 'params': {'server': 'server name', 'tool': 'tool name', 'arguments': 'JSON object text'}, 'risk': 'costly', 'always_confirm': True, 'permission': 'network',
                 'fn': guarded(lambda a: self.mcp(str(a.get('server', ''))).call_tool(str(a.get('tool', '')), _json_args(a.get('arguments'))))},
            ]
        if _playwright_available():
            if self._browser_agent is None:
                try:
                    from loky_browser_agent import LUNABrowserAgent
                    self._browser_agent = LUNABrowserAgent(
                        authorize=self._authorize_browser_tool
                    )
                except Exception as exc:
                    raise IntegrationError(
                        f'تعذر تهيئة وكيل المتصفح ({type(exc).__name__}).'
                    ) from None
            specs.extend(self._browser_agent.tool_specs())
        return specs

    def close(self) -> None:
        """Release cached integration sessions and the isolated browser worker."""
        for client in list(self._mcp.values()):
            try:
                close = getattr(client, 'close', None)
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
)
HTTP_HEADER_NAME_RE = re.compile(r"^[!#$%&'*+.^_`|~0-9A-Za-z-]{1,128}$")
REPO_RE = re.compile(r'^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+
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
def _validate_mcp_url(url: str) -> str:
    value = str(url or "").strip()
    if not value or any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise IntegrationError("عنوان خادم MCP غير صالح.")
    try:
        parsed = urlparse(value)
        raw_hostname = (parsed.hostname or "").lower()
        _ = parsed.port
    except ValueError:
        raise IntegrationError("عنوان خادم MCP غير صالح.") from None
    if (
        not raw_hostname
        or raw_hostname.endswith("..")
        or parsed.username is not None
        or parsed.password is not None
        or parsed.fragment
    ):
        raise IntegrationError("عنوان MCP يجب ألا يتضمن بيانات دخول أو fragment.")
    hostname = raw_hostname[:-1] if raw_hostname.endswith(".") else raw_hostname
    scheme = parsed.scheme.lower()
    local_http = scheme == "http" and hostname in LOCAL_MCP_HOSTS
    if scheme == "http" and not local_http:
        raise IntegrationError("خادم MCP البعيد يجب أن يستخدم HTTPS؛ HTTP مسموح على localhost فقط.")
    if scheme != "https" and not local_http:
        raise IntegrationError("خادم MCP البعيد يجب أن يستخدم HTTPS؛ HTTP مسموح على localhost فقط.")

    if scheme == "https":
        try:
            address = ipaddress.ip_address(hostname)
        except ValueError:
            try:
                ascii_hostname = hostname.encode("idna").decode("ascii").lower()
            except UnicodeError:
                raise IntegrationError("اسم مضيف MCP غير صالح.") from None
            is_internal_name = (
                ascii_hostname == "localhost"
                or any(
                    ascii_hostname.endswith(suffix)
                    for suffix in NON_PUBLIC_MCP_SUFFIXES
                )
            )
            # Reject legacy numeric IPv4 spellings (for example 127.1,
            # 2130706433 or 0x7f000001) as well as single-label hostnames.
            if (
                is_internal_name
                or "." not in ascii_hostname
                or LEGACY_IP_RE.fullmatch(ascii_hostname)
                or not DNS_HOST_RE.fullmatch(ascii_hostname)
            ):
                raise IntegrationError(
                    "عنوان MCP عبر HTTPS يجب أن يستخدم اسم مضيف عام، وليس عنوانًا محليًا أو داخليًا."
                )
        else:
            if not address.is_global:
                raise IntegrationError(
                    "عناوين IP الخاصة أو المحلية أو المحجوزة غير مسموح بها لخادم MCP البعيد."
                )
    return value


def _model_payload(value: Any) -> dict:
    if isinstance(value, dict):
        return value
    dump = getattr(value, "model_dump", None)
    if callable(dump):
        try:
            result = dump(mode="json", by_alias=True, exclude_none=True)
            return result if isinstance(result, dict) else {}
        except Exception:
            return {}
    return {}


class MCPClient:
    """LUNA adapter over the official MCP SDK with modern/legacy negotiation."""

    def __init__(
        self,
        url: str,
        headers: dict | None = None,
        timeout: float = 25,
        secrets: list[str] | None = None,
        authorize: Callable[[str], Any] | None = None,
    ):
        self.url = _validate_mcp_url(url)
        self.headers: dict[str, str] = {}
        reserved_headers = {"host", "content-length", "transfer-encoding", "connection"}
        for raw_name, raw_value in dict(headers or {}).items():
            name, value = str(raw_name), str(raw_value)
            if not HTTP_HEADER_NAME_RE.fullmatch(name) or name.lower() in reserved_headers:
                raise IntegrationError("اسم ترويسة HTTP غير صالح لإعداد خادم MCP.")
            if len(value) > 8192 or any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
                raise IntegrationError("قيمة ترويسة HTTP غير صالحة أو أطول من الحد المسموح.")
            self.headers[name] = value
        self.timeout = max(2.0, min(float(timeout), 120.0))
        self.secrets = [str(item) for item in (secrets or []) if item]
        self.authorize = authorize

    def _authorize(self, operation: str) -> None:
        description = f"MCP endpoint operation: {operation}"
        try:
            if self.authorize is None:
                import luna_gate
                luna_gate.require("network", description, origin="agent")
                return
            if self.authorize(operation) is False:
                raise PermissionError("network authorization denied")
        except Exception as exc:
            raise IntegrationError(
                f"تم رفض اتصال MCP بواسطة بوابة صلاحيات الشبكة ({type(exc).__name__})."
            ) from None

    @asynccontextmanager
    async def _build_client(self):
        try:
            import httpx2
            from mcp import Client
            from mcp.client.streamable_http import streamable_http_client
        except ImportError:
            raise IntegrationError("مكتبة MCP الرسمية غير مثبتة؛ ثبّت متطلبات المشروع ثم أعد المحاولة.") from None
        timeout = httpx2.Timeout(
            connect=self.timeout,
            read=max(self.timeout, 90.0),
            write=self.timeout,
            pool=self.timeout,
        )
        async with httpx2.AsyncClient(
            headers=self.headers,
            timeout=timeout,
            follow_redirects=False,
        ) as http_client:
            transport = streamable_http_client(
                self.url,
                http_client=http_client,
                max_sse_event_size=MAX_MCP_SSE_EVENT_BYTES,
            )
            async with Client(
                transport,
                mode="auto",
                read_timeout_seconds=max(self.timeout, 90.0),
            ) as client:
                yield client

    def _run(self, operation: str, callback: Callable[[Any], Any]) -> Any:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            pass
        else:
            raise IntegrationError("استدعاء MCP المتزامن لا يعمل داخل event loop قائم؛ استخدم عاملًا خلفيًا.")
        self._authorize(operation)

        async def execute():
            async with self._build_client() as client:
                return await callback(client)

        try:
            return asyncio.run(execute())
        except IntegrationError:
            raise
        except Exception as exc:
            detail = _scrub(f"{type(exc).__name__}: {exc}", self.secrets)
            raise IntegrationError("تعذر إكمال طلب MCP: " + _clip(detail, 350)) from None

    def list_tools(self) -> list[dict]:
        async def fetch_all(client):
            rows: list[dict] = []
            cursor = None
            for _ in range(10):
                page = await client.list_tools(cursor=cursor)
                page_payload = _model_payload(page)
                page_tools = getattr(page, "tools", None)
                if page_tools is None:
                    page_tools = page_payload.get("tools", [])
                for tool in page_tools or []:
                    item = _model_payload(tool)
                    if item:
                        rows.append(item)
                    if len(rows) >= MAX_MCP_TOOLS:
                        return rows[:MAX_MCP_TOOLS]
                cursor = getattr(page, "next_cursor", None) or page_payload.get("nextCursor")
                if not cursor:
                    break
            return rows[:MAX_MCP_TOOLS]
        return self._run("tools/list", fetch_all)

    def call_tool(self, name: str, arguments: dict | None = None) -> str:
        tool_name = str(name or "").strip()
        if not tool_name or len(tool_name) > 256 or any(ord(ch) < 32 for ch in tool_name):
            raise IntegrationError("اسم أداة MCP غير صالح.")
        if arguments is not None and not isinstance(arguments, dict):
            raise IntegrationError("وسائط أداة MCP يجب أن تكون كائن JSON.")
        params = dict(arguments or {})

        async def invoke(client):
            return await client.call_tool(tool_name, params)

        result = self._run("tools/call:" + tool_name, invoke)
        payload = _model_payload(result)
        parts = [
            str(item.get("text", ""))
            for item in payload.get("content", [])
            if isinstance(item, dict) and item.get("type") == "text" and item.get("text")
        ]
        output = "\n".join(parts)
        if not output:
            structured = payload.get("structuredContent", payload.get("structured_content"))
            output = json.dumps(structured if structured is not None else payload, ensure_ascii=False)
        output = _scrub(output, self.secrets)
        if payload.get("isError", payload.get("is_error", getattr(result, "is_error", False))):
            raise IntegrationError("أداة MCP أعادت خطأ: " + _clip(output, 400))
        return _clip(output)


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
    """Load opt-in MCP endpoints from integrations.json; credentials remain environment-only."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    rows = data.get("servers", []) if isinstance(data, dict) else []
    if not isinstance(rows, list):
        return {}
    out = {}
    for item in rows:
        if not isinstance(item, dict):
            continue
        raw_name = str(item.get("name", "")).strip().lower()
        name = re.sub(r"[^a-z0-9_-]", "", raw_name)
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,39}", name or "") or name in PRESETS:
            continue
        url = str(item.get("url", "")).strip()
        try:
            _validate_mcp_url(url)
        except IntegrationError:
            continue
        key_env = str(item.get("key_env", "")).strip()
        if key_env and not ENV_NAME_RE.fullmatch(key_env):
            continue
        key_header = str(item.get("key_header", "Authorization")).strip()
        key_prefix = str(item.get("key_prefix", "Bearer "))
        if not HTTP_HEADER_NAME_RE.fullmatch(key_header):
            continue
        if len(key_prefix) > 32 or any(ord(ch) < 32 or ord(ch) == 127 for ch in key_prefix):
            continue
        out[name] = {
            "label": str(item.get("label") or name)[:80],
            "kind": "mcp",
            "url": url,
            "key_env": key_env,
            "key_header": key_header,
            "key_prefix": key_prefix,
            "key_optional": not bool(key_env),
            "help": "خادم MCP مخصص من integrations.json.",
        }
    return out

def _playwright_available() -> bool:
    try:
        return importlib.util.find_spec('playwright') is not None
    except (ImportError, ValueError):
        return False


class IntegrationHub:
    """Single entry point used by the UI and the agent."""

    def __init__(
        self,
        env=None,
        session=None,
        custom_path: Path | str | None = None,
        network_authorizer: Callable[[str, str], Any] | None = None,
    ):
        self.env = os.environ if env is None else env
        self.session = session
        self.network_authorizer = network_authorizer
        self.specs = dict(PRESETS)
        if custom_path:
            self.specs.update(load_custom_servers(custom_path))
        self._mcp: dict[str, MCPClient] = {}
        self._google_calendar_client = None
        self._browser_agent = None


    def _google_calendar_client_file(self) -> Path | None:
        value = str(self.env.get("LUNA_GOOGLE_OAUTH_CLIENT_FILE", "") or "").strip().strip('"')
        return Path(value).expanduser() if value else None

    def _google_calendar_token_file(self) -> Path:
        value = str(self.env.get("LUNA_GOOGLE_TOKEN_FILE", "") or "").strip().strip('"')
        if value:
            return Path(value).expanduser()
        if os.name == "nt" and self.env.get("LOCALAPPDATA"):
            root = Path(str(self.env.get("LOCALAPPDATA")))
        elif self.env.get("XDG_CONFIG_HOME"):
            root = Path(str(self.env.get("XDG_CONFIG_HOME")))
        else:
            root = Path.home() / ".config"
        return root / "luna-master" / "google_calendar_token.json"

    def google_calendar(self):
        client_file = self._google_calendar_client_file()
        if client_file is None or not client_file.is_file():
            raise IntegrationError(
                "ملف Google OAuth Desktop Client غير مضبوط. اضبط LUNA_GOOGLE_OAUTH_CLIENT_FILE في .env."
            )
        if self._google_calendar_client is None:
            try:
                from luna_google_calendar import GoogleCalendarClient
                self._google_calendar_client = GoogleCalendarClient(
                    client_file,
                    self._google_calendar_token_file(),
                    authorize=self._authorize_google_calendar,
                )
            except Exception as exc:
                raise IntegrationError(
                    f"تعذر تجهيز Google Calendar ({type(exc).__name__})."
                ) from None
        return self._google_calendar_client

    def _authorize_google_calendar(self, operation: str) -> None:
        description = f"Google Calendar: {operation}"
        try:
            if self.network_authorizer is not None:
                result = self.network_authorizer("google_calendar", operation)
                if result is False:
                    raise PermissionError("network authorization denied")
            else:
                import luna_gate
                luna_gate.require("network", description, origin="agent")
        except Exception as exc:
            raise IntegrationError(
                f"تم رفض الوصول إلى Google Calendar ({type(exc).__name__})."
            ) from None

    def _key(self, name: str) -> str:
        return (self.env.get(self.specs[name].get('key_env', ''), '') or '').strip()

    def status(self) -> list[dict]:
        rows = []
        for name, spec in self.specs.items():
            if spec.get('oauth'):
                state, detail = 'unsupported', spec['help']
            elif self._key(name) or spec.get('key_optional'):
                state, detail = 'ready', 'جاهز للاستخدام' + ('' if self._key(name) else ' (بدون مفتاح)')
            else:
                state, detail = 'missing_key', spec['help']
            rows.append({'name': name, 'label': spec['label'], 'kind': spec['kind'], 'state': state, 'detail': detail})
        calendar_file = self._google_calendar_client_file()
        calendar_ready = bool(calendar_file and calendar_file.is_file())
        rows.append({
            "name": "google_calendar",
            "label": "Google Calendar (read-only)",
            "kind": "oauth",
            "state": "ready" if calendar_ready else "needs_setup",
            "detail": (
                "ملف OAuth موجود؛ اختبار الاتصال سيطلب موافقة الشبكة ويفتح Google OAuth عند أول دخول."
                if calendar_ready else
                "أنشئ OAuth Client من نوع Desktop App واضبط LUNA_GOOGLE_OAUTH_CLIENT_FILE في .env."
            ),
        })
        browser_ready = _playwright_available()
        rows.append({
            'name': 'browser_agent',
            'label': 'LUNA Browser Agent (isolated Chromium)',
            'kind': 'local',
            'state': 'ready' if browser_ready else 'needs_setup',
            'detail': (
                'Playwright موجود. يستخدم ملف متصفح منفصلًا عن Chrome الشخصي، وقد يحتاج تثبيت Chromium.'
                if browser_ready else
                'ثبّت Playwright الاختياري ثم نفّذ: python -m playwright install chromium.'
            ),
        })
        return rows

    def github(self) -> GitHubClient:
        if not self._key('github'):
            raise IntegrationError(self.specs['github']['help'])
        return GitHubClient(self._key('github'), self.session)

    def _authorize_browser_tool(self, tool_name: str, description: str) -> None:
        """Require the exact one-use browser approval granted by ToolAgent."""
        try:
            from loky_agent_loop import central_permission_description
            import luna_gate
            detail = central_permission_description(tool_name, description)
            luna_gate.require('browser', detail, origin='agent')
        except Exception as exc:
            raise IntegrationError(
                f'تم رفض إجراء المتصفح بواسطة بوابة الصلاحيات المركزية ({type(exc).__name__}).'
            ) from None

    def _authorize_mcp(self, name: str, operation: str) -> None:
        description = f"MCP server {name}: {operation}"
        try:
            if self.network_authorizer is not None:
                result = self.network_authorizer(name, operation)
                if result is False:
                    raise PermissionError("network authorization denied")
            else:
                import luna_gate
                luna_gate.require("network", description, origin="agent")
        except Exception as exc:
            raise IntegrationError(
                f"تم رفض اتصال MCP بخادم {name} بواسطة بوابة صلاحيات الشبكة ({type(exc).__name__})."
            ) from None

    def mcp(self, name: str) -> MCPClient:
        spec = self.specs.get(name)
        if not spec or spec["kind"] != "mcp":
            raise IntegrationError("خادم MCP غير معروف: %s" % name)
        if spec.get("oauth"):
            raise IntegrationError(spec["help"])
        if name not in self._mcp:
            key = self._key(name)
            if not key and not spec.get("key_optional"):
                raise IntegrationError(spec["help"])
            headers = {spec["key_header"]: spec.get("key_prefix", "") + key} if key and spec.get("key_header") else {}
            self._mcp[name] = MCPClient(
                spec["url"],
                headers,
                secrets=[key],
                authorize=lambda operation, server=name: self._authorize_mcp(server, operation),
            )
        return self._mcp[name]


    def test(self, name: str) -> str:
        """Live connection test used by the UI's "test" button."""
        if name == 'browser_agent':
            if not _playwright_available():
                raise IntegrationError(
                    'Playwright غير مثبت. ثبّت requirements-optional.txt ثم نفّذ: '
                    'python -m playwright install chromium.'
                )
            return (
                'اعتماد Playwright موجود. سيبدأ أول أمر متصفح جلسة Chromium منفصلة '
                'داخل ملف LUNA المحلي؛ لا يتم استخدام ملف Chrome الشخصي.'
            )
        if name == "google_calendar":
            client_file = self._google_calendar_client_file()
            if not str(client_file) or not client_file.is_file():
                raise IntegrationError(
                    "أضف ملف OAuth Desktop Client واضبط LUNA_GOOGLE_OAUTH_CLIENT_FILE أولًا."
                )
            result = self.google_calendar().list_upcoming(days=1, max_results=1)
            return (
                "اتصال Google Calendar ناجح بصلاحية قراءة فقط. "
                f"عدد الأحداث خلال الـ24 ساعة القادمة: {result.get('count', 0)}."
            )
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
                except Exception as exc:
                    return 'تعذر التنفيذ (%s).' % type(exc).__name__
            return run

        specs: list[dict] = []
        calendar_file = self._google_calendar_client_file()
        if calendar_file is not None and calendar_file.is_file():
            specs += [
                {
                    "name": "google_calendar_upcoming",
                    "description": (
                        "Read upcoming events from the user's primary Google Calendar. "
                        "Read-only OAuth scope; requires an explicit user approval before network access."
                    ),
                    "params": {"days": "1-90 days ahead", "max_results": "1-50 events"},
                    "risk": "costly", "always_confirm": True, "permission": "network",
                    "fn": guarded(lambda a: json.dumps(
                        self.google_calendar().list_upcoming(
                            int(a.get("days", 7)), int(a.get("max_results", 10))
                        ), ensure_ascii=False, indent=1
                    )),
                },
                {
                    "name": "google_calendar_range",
                    "description": (
                        "Read events from a specific timezone-aware ISO 8601 date-time range "
                        "in the primary Google Calendar. This tool cannot create or modify events."
                    ),
                    "params": {
                        "start": "ISO 8601 date-time with timezone, e.g. 2026-12-05T09:00:00+02:00",
                        "end": "ISO 8601 date-time with timezone",
                        "max_results": "1-50 events",
                    },
                    "risk": "costly", "always_confirm": True, "permission": "network",
                    "fn": guarded(lambda a: json.dumps(
                        self.google_calendar().list_events(
                            str(a.get("start", "")), str(a.get("end", "")),
                            max_results=int(a.get("max_results", 25)),
                        ), ensure_ascii=False, indent=1
                    )),
                },
            ]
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
                  if s['kind'] == 'mcp' and not s.get('oauth') and (self._key(n) or s.get('key_optional'))]
        if usable:
            names = ', '.join(usable)
            specs += [
                {'name': 'mcp_list_tools', 'description': 'MCP: list the tools of a server with their input schemas. Servers: ' + names,
                 'params': {'server': 'server name'}, 'risk': 'costly', 'always_confirm': True, 'permission': 'network',
                 'fn': guarded(lambda a: json.dumps([{'name': t.get('name'), 'description': (t.get('description') or '')[:200],
                                                       'input': t.get('inputSchema', {}).get('properties', {})}
                                                      for t in self.mcp(str(a.get('server', ''))).list_tools()], ensure_ascii=False))},
                {'name': 'mcp_call', 'description': 'MCP: call one tool of a server. Use mcp_list_tools first to see its arguments. Servers: ' + names,
                 'params': {'server': 'server name', 'tool': 'tool name', 'arguments': 'JSON object text'}, 'risk': 'costly', 'always_confirm': True, 'permission': 'network',
                 'fn': guarded(lambda a: self.mcp(str(a.get('server', ''))).call_tool(str(a.get('tool', '')), _json_args(a.get('arguments'))))},
            ]
        if _playwright_available():
            if self._browser_agent is None:
                try:
                    from loky_browser_agent import LUNABrowserAgent
                    self._browser_agent = LUNABrowserAgent(
                        authorize=self._authorize_browser_tool
                    )
                except Exception as exc:
                    raise IntegrationError(
                        f'تعذر تهيئة وكيل المتصفح ({type(exc).__name__}).'
                    ) from None
            specs.extend(self._browser_agent.tool_specs())
        return specs

    def close(self) -> None:
        """Release cached integration sessions and the isolated browser worker."""
        for client in list(self._mcp.values()):
            try:
                close = getattr(client, 'close', None)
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
)
HTTP_HEADER_NAME_RE = re.compile(r"^[!#$%&'*+.^_`|~0-9A-Za-z-]{1,128}$")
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
def _validate_mcp_url(url: str) -> str:
    value = str(url or "").strip()
    if not value or any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise IntegrationError("عنوان خادم MCP غير صالح.")
    try:
        parsed = urlparse(value)
        raw_hostname = (parsed.hostname or "").lower()
        _ = parsed.port
    except ValueError:
        raise IntegrationError("عنوان خادم MCP غير صالح.") from None
    if (
        not raw_hostname
        or raw_hostname.endswith("..")
        or parsed.username is not None
        or parsed.password is not None
        or parsed.fragment
    ):
        raise IntegrationError("عنوان MCP يجب ألا يتضمن بيانات دخول أو fragment.")
    hostname = raw_hostname[:-1] if raw_hostname.endswith(".") else raw_hostname
    scheme = parsed.scheme.lower()
    local_http = scheme == "http" and hostname in LOCAL_MCP_HOSTS
    if scheme == "http" and not local_http:
        raise IntegrationError("خادم MCP البعيد يجب أن يستخدم HTTPS؛ HTTP مسموح على localhost فقط.")
    if scheme != "https" and not local_http:
        raise IntegrationError("خادم MCP البعيد يجب أن يستخدم HTTPS؛ HTTP مسموح على localhost فقط.")

    if scheme == "https":
        try:
            address = ipaddress.ip_address(hostname)
        except ValueError:
            try:
                ascii_hostname = hostname.encode("idna").decode("ascii").lower()
            except UnicodeError:
                raise IntegrationError("اسم مضيف MCP غير صالح.") from None
            is_internal_name = (
                ascii_hostname == "localhost"
                or any(
                    ascii_hostname.endswith(suffix)
                    for suffix in NON_PUBLIC_MCP_SUFFIXES
                )
            )
            # Reject legacy numeric IPv4 spellings (for example 127.1,
            # 2130706433 or 0x7f000001) as well as single-label hostnames.
            if (
                is_internal_name
                or "." not in ascii_hostname
                or LEGACY_IP_RE.fullmatch(ascii_hostname)
                or not DNS_HOST_RE.fullmatch(ascii_hostname)
            ):
                raise IntegrationError(
                    "عنوان MCP عبر HTTPS يجب أن يستخدم اسم مضيف عام، وليس عنوانًا محليًا أو داخليًا."
                )
        else:
            if not address.is_global:
                raise IntegrationError(
                    "عناوين IP الخاصة أو المحلية أو المحجوزة غير مسموح بها لخادم MCP البعيد."
                )
    return value


def _model_payload(value: Any) -> dict:
    if isinstance(value, dict):
        return value
    dump = getattr(value, "model_dump", None)
    if callable(dump):
        try:
            result = dump(mode="json", by_alias=True, exclude_none=True)
            return result if isinstance(result, dict) else {}
        except Exception:
            return {}
    return {}


class MCPClient:
    """LUNA adapter over the official MCP SDK with modern/legacy negotiation."""

    def __init__(
        self,
        url: str,
        headers: dict | None = None,
        timeout: float = 25,
        secrets: list[str] | None = None,
        authorize: Callable[[str], Any] | None = None,
    ):
        self.url = _validate_mcp_url(url)
        self.headers: dict[str, str] = {}
        reserved_headers = {"host", "content-length", "transfer-encoding", "connection"}
        for raw_name, raw_value in dict(headers or {}).items():
            name, value = str(raw_name), str(raw_value)
            if not HTTP_HEADER_NAME_RE.fullmatch(name) or name.lower() in reserved_headers:
                raise IntegrationError("اسم ترويسة HTTP غير صالح لإعداد خادم MCP.")
            if len(value) > 8192 or any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
                raise IntegrationError("قيمة ترويسة HTTP غير صالحة أو أطول من الحد المسموح.")
            self.headers[name] = value
        self.timeout = max(2.0, min(float(timeout), 120.0))
        self.secrets = [str(item) for item in (secrets or []) if item]
        self.authorize = authorize

    def _authorize(self, operation: str) -> None:
        description = f"MCP endpoint operation: {operation}"
        try:
            if self.authorize is None:
                import luna_gate
                luna_gate.require("network", description, origin="agent")
                return
            if self.authorize(operation) is False:
                raise PermissionError("network authorization denied")
        except Exception as exc:
            raise IntegrationError(
                f"تم رفض اتصال MCP بواسطة بوابة صلاحيات الشبكة ({type(exc).__name__})."
            ) from None

    @asynccontextmanager
    async def _build_client(self):
        try:
            import httpx2
            from mcp import Client
            from mcp.client.streamable_http import streamable_http_client
        except ImportError:
            raise IntegrationError("مكتبة MCP الرسمية غير مثبتة؛ ثبّت متطلبات المشروع ثم أعد المحاولة.") from None
        timeout = httpx2.Timeout(
            connect=self.timeout,
            read=max(self.timeout, 90.0),
            write=self.timeout,
            pool=self.timeout,
        )
        async with httpx2.AsyncClient(
            headers=self.headers,
            timeout=timeout,
            follow_redirects=False,
        ) as http_client:
            transport = streamable_http_client(
                self.url,
                http_client=http_client,
                max_sse_event_size=MAX_MCP_SSE_EVENT_BYTES,
            )
            async with Client(
                transport,
                mode="auto",
                read_timeout_seconds=max(self.timeout, 90.0),
            ) as client:
                yield client

    def _run(self, operation: str, callback: Callable[[Any], Any]) -> Any:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            pass
        else:
            raise IntegrationError("استدعاء MCP المتزامن لا يعمل داخل event loop قائم؛ استخدم عاملًا خلفيًا.")
        self._authorize(operation)

        async def execute():
            async with self._build_client() as client:
                return await callback(client)

        try:
            return asyncio.run(execute())
        except IntegrationError:
            raise
        except Exception as exc:
            detail = _scrub(f"{type(exc).__name__}: {exc}", self.secrets)
            raise IntegrationError("تعذر إكمال طلب MCP: " + _clip(detail, 350)) from None

    def list_tools(self) -> list[dict]:
        async def fetch_all(client):
            rows: list[dict] = []
            cursor = None
            for _ in range(10):
                page = await client.list_tools(cursor=cursor)
                page_payload = _model_payload(page)
                page_tools = getattr(page, "tools", None)
                if page_tools is None:
                    page_tools = page_payload.get("tools", [])
                for tool in page_tools or []:
                    item = _model_payload(tool)
                    if item:
                        rows.append(item)
                    if len(rows) >= MAX_MCP_TOOLS:
                        return rows[:MAX_MCP_TOOLS]
                cursor = getattr(page, "next_cursor", None) or page_payload.get("nextCursor")
                if not cursor:
                    break
            return rows[:MAX_MCP_TOOLS]
        return self._run("tools/list", fetch_all)

    def call_tool(self, name: str, arguments: dict | None = None) -> str:
        tool_name = str(name or "").strip()
        if not tool_name or len(tool_name) > 256 or any(ord(ch) < 32 for ch in tool_name):
            raise IntegrationError("اسم أداة MCP غير صالح.")
        if arguments is not None and not isinstance(arguments, dict):
            raise IntegrationError("وسائط أداة MCP يجب أن تكون كائن JSON.")
        params = dict(arguments or {})

        async def invoke(client):
            return await client.call_tool(tool_name, params)

        result = self._run("tools/call:" + tool_name, invoke)
        payload = _model_payload(result)
        parts = [
            str(item.get("text", ""))
            for item in payload.get("content", [])
            if isinstance(item, dict) and item.get("type") == "text" and item.get("text")
        ]
        output = "\n".join(parts)
        if not output:
            structured = payload.get("structuredContent", payload.get("structured_content"))
            output = json.dumps(structured if structured is not None else payload, ensure_ascii=False)
        output = _scrub(output, self.secrets)
        if payload.get("isError", payload.get("is_error", getattr(result, "is_error", False))):
            raise IntegrationError("أداة MCP أعادت خطأ: " + _clip(output, 400))
        return _clip(output)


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
    """Load opt-in MCP endpoints from integrations.json; credentials remain environment-only."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    rows = data.get("servers", []) if isinstance(data, dict) else []
    if not isinstance(rows, list):
        return {}
    out = {}
    for item in rows:
        if not isinstance(item, dict):
            continue
        raw_name = str(item.get("name", "")).strip().lower()
        name = re.sub(r"[^a-z0-9_-]", "", raw_name)
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,39}", name or "") or name in PRESETS:
            continue
        url = str(item.get("url", "")).strip()
        try:
            _validate_mcp_url(url)
        except IntegrationError:
            continue
        key_env = str(item.get("key_env", "")).strip()
        if key_env and not ENV_NAME_RE.fullmatch(key_env):
            continue
        key_header = str(item.get("key_header", "Authorization")).strip()
        key_prefix = str(item.get("key_prefix", "Bearer "))
        if not HTTP_HEADER_NAME_RE.fullmatch(key_header):
            continue
        if len(key_prefix) > 32 or any(ord(ch) < 32 or ord(ch) == 127 for ch in key_prefix):
            continue
        out[name] = {
            "label": str(item.get("label") or name)[:80],
            "kind": "mcp",
            "url": url,
            "key_env": key_env,
            "key_header": key_header,
            "key_prefix": key_prefix,
            "key_optional": not bool(key_env),
            "help": "خادم MCP مخصص من integrations.json.",
        }
    return out

def _playwright_available() -> bool:
    try:
        return importlib.util.find_spec('playwright') is not None
    except (ImportError, ValueError):
        return False


class IntegrationHub:
    """Single entry point used by the UI and the agent."""

    def __init__(
        self,
        env=None,
        session=None,
        custom_path: Path | str | None = None,
        network_authorizer: Callable[[str, str], Any] | None = None,
    ):
        self.env = os.environ if env is None else env
        self.session = session
        self.network_authorizer = network_authorizer
        self.specs = dict(PRESETS)
        if custom_path:
            self.specs.update(load_custom_servers(custom_path))
        self._mcp: dict[str, MCPClient] = {}
        self._google_calendar_client = None
        self._browser_agent = None


    def _google_calendar_client_file(self) -> Path | None:
        value = str(self.env.get("LUNA_GOOGLE_OAUTH_CLIENT_FILE", "") or "").strip().strip('"')
        return Path(value).expanduser() if value else None

    def _google_calendar_token_file(self) -> Path:
        value = str(self.env.get("LUNA_GOOGLE_TOKEN_FILE", "") or "").strip().strip('"')
        if value:
            return Path(value).expanduser()
        if os.name == "nt" and self.env.get("LOCALAPPDATA"):
            root = Path(str(self.env.get("LOCALAPPDATA")))
        elif self.env.get("XDG_CONFIG_HOME"):
            root = Path(str(self.env.get("XDG_CONFIG_HOME")))
        else:
            root = Path.home() / ".config"
        return root / "luna-master" / "google_calendar_token.json"

    def google_calendar(self):
        client_file = self._google_calendar_client_file()
        if client_file is None or not client_file.is_file():
            raise IntegrationError(
                "ملف Google OAuth Desktop Client غير مضبوط. اضبط LUNA_GOOGLE_OAUTH_CLIENT_FILE في .env."
            )
        if self._google_calendar_client is None:
            try:
                from luna_google_calendar import GoogleCalendarClient
                self._google_calendar_client = GoogleCalendarClient(
                    client_file,
                    self._google_calendar_token_file(),
                    authorize=self._authorize_google_calendar,
                )
            except Exception as exc:
                raise IntegrationError(
                    f"تعذر تجهيز Google Calendar ({type(exc).__name__})."
                ) from None
        return self._google_calendar_client

    def _authorize_google_calendar(self, operation: str) -> None:
        description = f"Google Calendar: {operation}"
        try:
            if self.network_authorizer is not None:
                result = self.network_authorizer("google_calendar", operation)
                if result is False:
                    raise PermissionError("network authorization denied")
            else:
                import luna_gate
                luna_gate.require("network", description, origin="agent")
        except Exception as exc:
            raise IntegrationError(
                f"تم رفض الوصول إلى Google Calendar ({type(exc).__name__})."
            ) from None

    def _key(self, name: str) -> str:
        return (self.env.get(self.specs[name].get('key_env', ''), '') or '').strip()

    def status(self) -> list[dict]:
        rows = []
        for name, spec in self.specs.items():
            if spec.get('oauth'):
                state, detail = 'unsupported', spec['help']
            elif self._key(name) or spec.get('key_optional'):
                state, detail = 'ready', 'جاهز للاستخدام' + ('' if self._key(name) else ' (بدون مفتاح)')
            else:
                state, detail = 'missing_key', spec['help']
            rows.append({'name': name, 'label': spec['label'], 'kind': spec['kind'], 'state': state, 'detail': detail})
        calendar_file = self._google_calendar_client_file()
        calendar_ready = bool(calendar_file and calendar_file.is_file())
        rows.append({
            "name": "google_calendar",
            "label": "Google Calendar (read-only)",
            "kind": "oauth",
            "state": "ready" if calendar_ready else "needs_setup",
            "detail": (
                "ملف OAuth موجود؛ اختبار الاتصال سيطلب موافقة الشبكة ويفتح Google OAuth عند أول دخول."
                if calendar_ready else
                "أنشئ OAuth Client من نوع Desktop App واضبط LUNA_GOOGLE_OAUTH_CLIENT_FILE في .env."
            ),
        })
        browser_ready = _playwright_available()
        rows.append({
            'name': 'browser_agent',
            'label': 'LUNA Browser Agent (isolated Chromium)',
            'kind': 'local',
            'state': 'ready' if browser_ready else 'needs_setup',
            'detail': (
                'Playwright موجود. يستخدم ملف متصفح منفصلًا عن Chrome الشخصي، وقد يحتاج تثبيت Chromium.'
                if browser_ready else
                'ثبّت Playwright الاختياري ثم نفّذ: python -m playwright install chromium.'
            ),
        })
        return rows

    def github(self) -> GitHubClient:
        if not self._key('github'):
            raise IntegrationError(self.specs['github']['help'])
        return GitHubClient(self._key('github'), self.session)

    def _authorize_browser_tool(self, tool_name: str, description: str) -> None:
        """Require the exact one-use browser approval granted by ToolAgent."""
        try:
            from loky_agent_loop import central_permission_description
            import luna_gate
            detail = central_permission_description(tool_name, description)
            luna_gate.require('browser', detail, origin='agent')
        except Exception as exc:
            raise IntegrationError(
                f'تم رفض إجراء المتصفح بواسطة بوابة الصلاحيات المركزية ({type(exc).__name__}).'
            ) from None

    def _authorize_mcp(self, name: str, operation: str) -> None:
        description = f"MCP server {name}: {operation}"
        try:
            if self.network_authorizer is not None:
                result = self.network_authorizer(name, operation)
                if result is False:
                    raise PermissionError("network authorization denied")
            else:
                import luna_gate
                luna_gate.require("network", description, origin="agent")
        except Exception as exc:
            raise IntegrationError(
                f"تم رفض اتصال MCP بخادم {name} بواسطة بوابة صلاحيات الشبكة ({type(exc).__name__})."
            ) from None

    def mcp(self, name: str) -> MCPClient:
        spec = self.specs.get(name)
        if not spec or spec["kind"] != "mcp":
            raise IntegrationError("خادم MCP غير معروف: %s" % name)
        if spec.get("oauth"):
            raise IntegrationError(spec["help"])
        if name not in self._mcp:
            key = self._key(name)
            if not key and not spec.get("key_optional"):
                raise IntegrationError(spec["help"])
            headers = {spec["key_header"]: spec.get("key_prefix", "") + key} if key and spec.get("key_header") else {}
            self._mcp[name] = MCPClient(
                spec["url"],
                headers,
                secrets=[key],
                authorize=lambda operation, server=name: self._authorize_mcp(server, operation),
            )
        return self._mcp[name]


    def test(self, name: str) -> str:
        """Live connection test used by the UI's "test" button."""
        if name == 'browser_agent':
            if not _playwright_available():
                raise IntegrationError(
                    'Playwright غير مثبت. ثبّت requirements-optional.txt ثم نفّذ: '
                    'python -m playwright install chromium.'
                )
            return (
                'اعتماد Playwright موجود. سيبدأ أول أمر متصفح جلسة Chromium منفصلة '
                'داخل ملف LUNA المحلي؛ لا يتم استخدام ملف Chrome الشخصي.'
            )
        if name == "google_calendar":
            client_file = self._google_calendar_client_file()
            if not str(client_file) or not client_file.is_file():
                raise IntegrationError(
                    "أضف ملف OAuth Desktop Client واضبط LUNA_GOOGLE_OAUTH_CLIENT_FILE أولًا."
                )
            result = self.google_calendar().list_upcoming(days=1, max_results=1)
            return (
                "اتصال Google Calendar ناجح بصلاحية قراءة فقط. "
                f"عدد الأحداث خلال الـ24 ساعة القادمة: {result.get('count', 0)}."
            )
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
                except Exception as exc:
                    return 'تعذر التنفيذ (%s).' % type(exc).__name__
            return run

        specs: list[dict] = []
        calendar_file = self._google_calendar_client_file()
        if calendar_file is not None and calendar_file.is_file():
            specs += [
                {
                    "name": "google_calendar_upcoming",
                    "description": (
                        "Read upcoming events from the user's primary Google Calendar. "
                        "Read-only OAuth scope; requires an explicit user approval before network access."
                    ),
                    "params": {"days": "1-90 days ahead", "max_results": "1-50 events"},
                    "risk": "costly", "always_confirm": True, "permission": "network",
                    "fn": guarded(lambda a: json.dumps(
                        self.google_calendar().list_upcoming(
                            int(a.get("days", 7)), int(a.get("max_results", 10))
                        ), ensure_ascii=False, indent=1
                    )),
                },
                {
                    "name": "google_calendar_range",
                    "description": (
                        "Read events from a specific timezone-aware ISO 8601 date-time range "
                        "in the primary Google Calendar. This tool cannot create or modify events."
                    ),
                    "params": {
                        "start": "ISO 8601 date-time with timezone, e.g. 2026-12-05T09:00:00+02:00",
                        "end": "ISO 8601 date-time with timezone",
                        "max_results": "1-50 events",
                    },
                    "risk": "costly", "always_confirm": True, "permission": "network",
                    "fn": guarded(lambda a: json.dumps(
                        self.google_calendar().list_events(
                            str(a.get("start", "")), str(a.get("end", "")),
                            max_results=int(a.get("max_results", 25)),
                        ), ensure_ascii=False, indent=1
                    )),
                },
            ]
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
                  if s['kind'] == 'mcp' and not s.get('oauth') and (self._key(n) or s.get('key_optional'))]
        if usable:
            names = ', '.join(usable)
            specs += [
                {'name': 'mcp_list_tools', 'description': 'MCP: list the tools of a server with their input schemas. Servers: ' + names,
                 'params': {'server': 'server name'}, 'risk': 'costly', 'always_confirm': True, 'permission': 'network',
                 'fn': guarded(lambda a: json.dumps([{'name': t.get('name'), 'description': (t.get('description') or '')[:200],
                                                       'input': t.get('inputSchema', {}).get('properties', {})}
                                                      for t in self.mcp(str(a.get('server', ''))).list_tools()], ensure_ascii=False))},
                {'name': 'mcp_call', 'description': 'MCP: call one tool of a server. Use mcp_list_tools first to see its arguments. Servers: ' + names,
                 'params': {'server': 'server name', 'tool': 'tool name', 'arguments': 'JSON object text'}, 'risk': 'costly', 'always_confirm': True, 'permission': 'network',
                 'fn': guarded(lambda a: self.mcp(str(a.get('server', ''))).call_tool(str(a.get('tool', '')), _json_args(a.get('arguments'))))},
            ]
        if _playwright_available():
            if self._browser_agent is None:
                try:
                    from loky_browser_agent import LUNABrowserAgent
                    self._browser_agent = LUNABrowserAgent(
                        authorize=self._authorize_browser_tool
                    )
                except Exception as exc:
                    raise IntegrationError(
                        f'تعذر تهيئة وكيل المتصفح ({type(exc).__name__}).'
                    ) from None
            specs.extend(self._browser_agent.tool_specs())
        return specs

    def close(self) -> None:
        """Release cached integration sessions and the isolated browser worker."""
        for client in list(self._mcp.values()):
            try:
                close = getattr(client, 'close', None)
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
)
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
def _validate_mcp_url(url: str) -> str:
    value = str(url or "").strip()
    if not value or any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise IntegrationError("عنوان خادم MCP غير صالح.")
    try:
        parsed = urlparse(value)
        raw_hostname = (parsed.hostname or "").lower()
        _ = parsed.port
    except ValueError:
        raise IntegrationError("عنوان خادم MCP غير صالح.") from None
    if (
        not raw_hostname
        or raw_hostname.endswith("..")
        or parsed.username is not None
        or parsed.password is not None
        or parsed.fragment
    ):
        raise IntegrationError("عنوان MCP يجب ألا يتضمن بيانات دخول أو fragment.")
    hostname = raw_hostname[:-1] if raw_hostname.endswith(".") else raw_hostname
    scheme = parsed.scheme.lower()
    local_http = scheme == "http" and hostname in LOCAL_MCP_HOSTS
    if scheme == "http" and not local_http:
        raise IntegrationError("خادم MCP البعيد يجب أن يستخدم HTTPS؛ HTTP مسموح على localhost فقط.")
    if scheme != "https" and not local_http:
        raise IntegrationError("خادم MCP البعيد يجب أن يستخدم HTTPS؛ HTTP مسموح على localhost فقط.")

    if scheme == "https":
        try:
            address = ipaddress.ip_address(hostname)
        except ValueError:
            try:
                ascii_hostname = hostname.encode("idna").decode("ascii").lower()
            except UnicodeError:
                raise IntegrationError("اسم مضيف MCP غير صالح.") from None
            is_internal_name = (
                ascii_hostname == "localhost"
                or any(
                    ascii_hostname.endswith(suffix)
                    for suffix in NON_PUBLIC_MCP_SUFFIXES
                )
            )
            # Reject legacy numeric IPv4 spellings (for example 127.1,
            # 2130706433 or 0x7f000001) as well as single-label hostnames.
            if (
                is_internal_name
                or "." not in ascii_hostname
                or LEGACY_IP_RE.fullmatch(ascii_hostname)
                or not DNS_HOST_RE.fullmatch(ascii_hostname)
            ):
                raise IntegrationError(
                    "عنوان MCP عبر HTTPS يجب أن يستخدم اسم مضيف عام، وليس عنوانًا محليًا أو داخليًا."
                )
        else:
            if not address.is_global:
                raise IntegrationError(
                    "عناوين IP الخاصة أو المحلية أو المحجوزة غير مسموح بها لخادم MCP البعيد."
                )
    return value


def _model_payload(value: Any) -> dict:
    if isinstance(value, dict):
        return value
    dump = getattr(value, "model_dump", None)
    if callable(dump):
        try:
            result = dump(mode="json", by_alias=True, exclude_none=True)
            return result if isinstance(result, dict) else {}
        except Exception:
            return {}
    return {}


class MCPClient:
    """LUNA adapter over the official MCP SDK with modern/legacy negotiation."""

    def __init__(
        self,
        url: str,
        headers: dict | None = None,
        timeout: float = 25,
        secrets: list[str] | None = None,
        authorize: Callable[[str], Any] | None = None,
    ):
        self.url = _validate_mcp_url(url)
        self.headers: dict[str, str] = {}
        reserved_headers = {"host", "content-length", "transfer-encoding", "connection"}
        for raw_name, raw_value in dict(headers or {}).items():
            name, value = str(raw_name), str(raw_value)
            if not HTTP_HEADER_NAME_RE.fullmatch(name) or name.lower() in reserved_headers:
                raise IntegrationError("اسم ترويسة HTTP غير صالح لإعداد خادم MCP.")
            if len(value) > 8192 or any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
                raise IntegrationError("قيمة ترويسة HTTP غير صالحة أو أطول من الحد المسموح.")
            self.headers[name] = value
        self.timeout = max(2.0, min(float(timeout), 120.0))
        self.secrets = [str(item) for item in (secrets or []) if item]
        self.authorize = authorize

    def _authorize(self, operation: str) -> None:
        description = f"MCP endpoint operation: {operation}"
        try:
            if self.authorize is None:
                import luna_gate
                luna_gate.require("network", description, origin="agent")
                return
            if self.authorize(operation) is False:
                raise PermissionError("network authorization denied")
        except Exception as exc:
            raise IntegrationError(
                f"تم رفض اتصال MCP بواسطة بوابة صلاحيات الشبكة ({type(exc).__name__})."
            ) from None

    @asynccontextmanager
    async def _build_client(self):
        try:
            import httpx2
            from mcp import Client
            from mcp.client.streamable_http import streamable_http_client
        except ImportError:
            raise IntegrationError("مكتبة MCP الرسمية غير مثبتة؛ ثبّت متطلبات المشروع ثم أعد المحاولة.") from None
        timeout = httpx2.Timeout(
            connect=self.timeout,
            read=max(self.timeout, 90.0),
            write=self.timeout,
            pool=self.timeout,
        )
        async with httpx2.AsyncClient(
            headers=self.headers,
            timeout=timeout,
            follow_redirects=False,
        ) as http_client:
            transport = streamable_http_client(
                self.url,
                http_client=http_client,
                max_sse_event_size=MAX_MCP_SSE_EVENT_BYTES,
            )
            async with Client(
                transport,
                mode="auto",
                read_timeout_seconds=max(self.timeout, 90.0),
            ) as client:
                yield client

    def _run(self, operation: str, callback: Callable[[Any], Any]) -> Any:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            pass
        else:
            raise IntegrationError("استدعاء MCP المتزامن لا يعمل داخل event loop قائم؛ استخدم عاملًا خلفيًا.")
        self._authorize(operation)

        async def execute():
            async with self._build_client() as client:
                return await callback(client)

        try:
            return asyncio.run(execute())
        except IntegrationError:
            raise
        except Exception as exc:
            detail = _scrub(f"{type(exc).__name__}: {exc}", self.secrets)
            raise IntegrationError("تعذر إكمال طلب MCP: " + _clip(detail, 350)) from None

    def list_tools(self) -> list[dict]:
        async def fetch_all(client):
            rows: list[dict] = []
            cursor = None
            for _ in range(10):
                page = await client.list_tools(cursor=cursor)
                page_payload = _model_payload(page)
                page_tools = getattr(page, "tools", None)
                if page_tools is None:
                    page_tools = page_payload.get("tools", [])
                for tool in page_tools or []:
                    item = _model_payload(tool)
                    if item:
                        rows.append(item)
                    if len(rows) >= MAX_MCP_TOOLS:
                        return rows[:MAX_MCP_TOOLS]
                cursor = getattr(page, "next_cursor", None) or page_payload.get("nextCursor")
                if not cursor:
                    break
            return rows[:MAX_MCP_TOOLS]
        return self._run("tools/list", fetch_all)

    def call_tool(self, name: str, arguments: dict | None = None) -> str:
        tool_name = str(name or "").strip()
        if not tool_name or len(tool_name) > 256 or any(ord(ch) < 32 for ch in tool_name):
            raise IntegrationError("اسم أداة MCP غير صالح.")
        if arguments is not None and not isinstance(arguments, dict):
            raise IntegrationError("وسائط أداة MCP يجب أن تكون كائن JSON.")
        params = dict(arguments or {})

        async def invoke(client):
            return await client.call_tool(tool_name, params)

        result = self._run("tools/call:" + tool_name, invoke)
        payload = _model_payload(result)
        parts = [
            str(item.get("text", ""))
            for item in payload.get("content", [])
            if isinstance(item, dict) and item.get("type") == "text" and item.get("text")
        ]
        output = "\n".join(parts)
        if not output:
            structured = payload.get("structuredContent", payload.get("structured_content"))
            output = json.dumps(structured if structured is not None else payload, ensure_ascii=False)
        output = _scrub(output, self.secrets)
        if payload.get("isError", payload.get("is_error", getattr(result, "is_error", False))):
            raise IntegrationError("أداة MCP أعادت خطأ: " + _clip(output, 400))
        return _clip(output)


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
    """Load opt-in MCP endpoints from integrations.json; credentials remain environment-only."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    rows = data.get("servers", []) if isinstance(data, dict) else []
    if not isinstance(rows, list):
        return {}
    out = {}
    for item in rows:
        if not isinstance(item, dict):
            continue
        raw_name = str(item.get("name", "")).strip().lower()
        name = re.sub(r"[^a-z0-9_-]", "", raw_name)
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,39}", name or "") or name in PRESETS:
            continue
        url = str(item.get("url", "")).strip()
        try:
            _validate_mcp_url(url)
        except IntegrationError:
            continue
        key_env = str(item.get("key_env", "")).strip()
        if key_env and not ENV_NAME_RE.fullmatch(key_env):
            continue
        key_header = str(item.get("key_header", "Authorization")).strip()
        key_prefix = str(item.get("key_prefix", "Bearer "))
        if not HTTP_HEADER_NAME_RE.fullmatch(key_header):
            continue
        if len(key_prefix) > 32 or any(ord(ch) < 32 or ord(ch) == 127 for ch in key_prefix):
            continue
        out[name] = {
            "label": str(item.get("label") or name)[:80],
            "kind": "mcp",
            "url": url,
            "key_env": key_env,
            "key_header": key_header,
            "key_prefix": key_prefix,
            "key_optional": not bool(key_env),
            "help": "خادم MCP مخصص من integrations.json.",
        }
    return out

def _playwright_available() -> bool:
    try:
        return importlib.util.find_spec('playwright') is not None
    except (ImportError, ValueError):
        return False


class IntegrationHub:
    """Single entry point used by the UI and the agent."""

    def __init__(
        self,
        env=None,
        session=None,
        custom_path: Path | str | None = None,
        network_authorizer: Callable[[str, str], Any] | None = None,
    ):
        self.env = os.environ if env is None else env
        self.session = session
        self.network_authorizer = network_authorizer
        self.specs = dict(PRESETS)
        if custom_path:
            self.specs.update(load_custom_servers(custom_path))
        self._mcp: dict[str, MCPClient] = {}
        self._google_calendar_client = None
        self._browser_agent = None


    def _google_calendar_client_file(self) -> Path | None:
        value = str(self.env.get("LUNA_GOOGLE_OAUTH_CLIENT_FILE", "") or "").strip().strip('"')
        return Path(value).expanduser() if value else None

    def _google_calendar_token_file(self) -> Path:
        value = str(self.env.get("LUNA_GOOGLE_TOKEN_FILE", "") or "").strip().strip('"')
        if value:
            return Path(value).expanduser()
        if os.name == "nt" and self.env.get("LOCALAPPDATA"):
            root = Path(str(self.env.get("LOCALAPPDATA")))
        elif self.env.get("XDG_CONFIG_HOME"):
            root = Path(str(self.env.get("XDG_CONFIG_HOME")))
        else:
            root = Path.home() / ".config"
        return root / "luna-master" / "google_calendar_token.json"

    def google_calendar(self):
        client_file = self._google_calendar_client_file()
        if client_file is None or not client_file.is_file():
            raise IntegrationError(
                "ملف Google OAuth Desktop Client غير مضبوط. اضبط LUNA_GOOGLE_OAUTH_CLIENT_FILE في .env."
            )
        if self._google_calendar_client is None:
            try:
                from luna_google_calendar import GoogleCalendarClient
                self._google_calendar_client = GoogleCalendarClient(
                    client_file,
                    self._google_calendar_token_file(),
                    authorize=self._authorize_google_calendar,
                )
            except Exception as exc:
                raise IntegrationError(
                    f"تعذر تجهيز Google Calendar ({type(exc).__name__})."
                ) from None
        return self._google_calendar_client

    def _authorize_google_calendar(self, operation: str) -> None:
        description = f"Google Calendar: {operation}"
        try:
            if self.network_authorizer is not None:
                result = self.network_authorizer("google_calendar", operation)
                if result is False:
                    raise PermissionError("network authorization denied")
            else:
                import luna_gate
                luna_gate.require("network", description, origin="agent")
        except Exception as exc:
            raise IntegrationError(
                f"تم رفض الوصول إلى Google Calendar ({type(exc).__name__})."
            ) from None

    def _key(self, name: str) -> str:
        return (self.env.get(self.specs[name].get('key_env', ''), '') or '').strip()

    def status(self) -> list[dict]:
        rows = []
        for name, spec in self.specs.items():
            if spec.get('oauth'):
                state, detail = 'unsupported', spec['help']
            elif self._key(name) or spec.get('key_optional'):
                state, detail = 'ready', 'جاهز للاستخدام' + ('' if self._key(name) else ' (بدون مفتاح)')
            else:
                state, detail = 'missing_key', spec['help']
            rows.append({'name': name, 'label': spec['label'], 'kind': spec['kind'], 'state': state, 'detail': detail})
        calendar_file = self._google_calendar_client_file()
        calendar_ready = bool(calendar_file and calendar_file.is_file())
        rows.append({
            "name": "google_calendar",
            "label": "Google Calendar (read-only)",
            "kind": "oauth",
            "state": "ready" if calendar_ready else "needs_setup",
            "detail": (
                "ملف OAuth موجود؛ اختبار الاتصال سيطلب موافقة الشبكة ويفتح Google OAuth عند أول دخول."
                if calendar_ready else
                "أنشئ OAuth Client من نوع Desktop App واضبط LUNA_GOOGLE_OAUTH_CLIENT_FILE في .env."
            ),
        })
        browser_ready = _playwright_available()
        rows.append({
            'name': 'browser_agent',
            'label': 'LUNA Browser Agent (isolated Chromium)',
            'kind': 'local',
            'state': 'ready' if browser_ready else 'needs_setup',
            'detail': (
                'Playwright موجود. يستخدم ملف متصفح منفصلًا عن Chrome الشخصي، وقد يحتاج تثبيت Chromium.'
                if browser_ready else
                'ثبّت Playwright الاختياري ثم نفّذ: python -m playwright install chromium.'
            ),
        })
        return rows

    def github(self) -> GitHubClient:
        if not self._key('github'):
            raise IntegrationError(self.specs['github']['help'])
        return GitHubClient(self._key('github'), self.session)

    def _authorize_browser_tool(self, tool_name: str, description: str) -> None:
        """Require the exact one-use browser approval granted by ToolAgent."""
        try:
            from loky_agent_loop import central_permission_description
            import luna_gate
            detail = central_permission_description(tool_name, description)
            luna_gate.require('browser', detail, origin='agent')
        except Exception as exc:
            raise IntegrationError(
                f'تم رفض إجراء المتصفح بواسطة بوابة الصلاحيات المركزية ({type(exc).__name__}).'
            ) from None

    def _authorize_mcp(self, name: str, operation: str) -> None:
        description = f"MCP server {name}: {operation}"
        try:
            if self.network_authorizer is not None:
                result = self.network_authorizer(name, operation)
                if result is False:
                    raise PermissionError("network authorization denied")
            else:
                import luna_gate
                luna_gate.require("network", description, origin="agent")
        except Exception as exc:
            raise IntegrationError(
                f"تم رفض اتصال MCP بخادم {name} بواسطة بوابة صلاحيات الشبكة ({type(exc).__name__})."
            ) from None

    def mcp(self, name: str) -> MCPClient:
        spec = self.specs.get(name)
        if not spec or spec["kind"] != "mcp":
            raise IntegrationError("خادم MCP غير معروف: %s" % name)
        if spec.get("oauth"):
            raise IntegrationError(spec["help"])
        if name not in self._mcp:
            key = self._key(name)
            if not key and not spec.get("key_optional"):
                raise IntegrationError(spec["help"])
            headers = {spec["key_header"]: spec.get("key_prefix", "") + key} if key and spec.get("key_header") else {}
            self._mcp[name] = MCPClient(
                spec["url"],
                headers,
                secrets=[key],
                authorize=lambda operation, server=name: self._authorize_mcp(server, operation),
            )
        return self._mcp[name]


    def test(self, name: str) -> str:
        """Live connection test used by the UI's "test" button."""
        if name == 'browser_agent':
            if not _playwright_available():
                raise IntegrationError(
                    'Playwright غير مثبت. ثبّت requirements-optional.txt ثم نفّذ: '
                    'python -m playwright install chromium.'
                )
            return (
                'اعتماد Playwright موجود. سيبدأ أول أمر متصفح جلسة Chromium منفصلة '
                'داخل ملف LUNA المحلي؛ لا يتم استخدام ملف Chrome الشخصي.'
            )
        if name == "google_calendar":
            client_file = self._google_calendar_client_file()
            if not str(client_file) or not client_file.is_file():
                raise IntegrationError(
                    "أضف ملف OAuth Desktop Client واضبط LUNA_GOOGLE_OAUTH_CLIENT_FILE أولًا."
                )
            result = self.google_calendar().list_upcoming(days=1, max_results=1)
            return (
                "اتصال Google Calendar ناجح بصلاحية قراءة فقط. "
                f"عدد الأحداث خلال الـ24 ساعة القادمة: {result.get('count', 0)}."
            )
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
                except Exception as exc:
                    return 'تعذر التنفيذ (%s).' % type(exc).__name__
            return run

        specs: list[dict] = []
        calendar_file = self._google_calendar_client_file()
        if calendar_file is not None and calendar_file.is_file():
            specs += [
                {
                    "name": "google_calendar_upcoming",
                    "description": (
                        "Read upcoming events from the user's primary Google Calendar. "
                        "Read-only OAuth scope; requires an explicit user approval before network access."
                    ),
                    "params": {"days": "1-90 days ahead", "max_results": "1-50 events"},
                    "risk": "costly", "always_confirm": True, "permission": "network",
                    "fn": guarded(lambda a: json.dumps(
                        self.google_calendar().list_upcoming(
                            int(a.get("days", 7)), int(a.get("max_results", 10))
                        ), ensure_ascii=False, indent=1
                    )),
                },
                {
                    "name": "google_calendar_range",
                    "description": (
                        "Read events from a specific timezone-aware ISO 8601 date-time range "
                        "in the primary Google Calendar. This tool cannot create or modify events."
                    ),
                    "params": {
                        "start": "ISO 8601 date-time with timezone, e.g. 2026-12-05T09:00:00+02:00",
                        "end": "ISO 8601 date-time with timezone",
                        "max_results": "1-50 events",
                    },
                    "risk": "costly", "always_confirm": True, "permission": "network",
                    "fn": guarded(lambda a: json.dumps(
                        self.google_calendar().list_events(
                            str(a.get("start", "")), str(a.get("end", "")),
                            max_results=int(a.get("max_results", 25)),
                        ), ensure_ascii=False, indent=1
                    )),
                },
            ]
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
                  if s['kind'] == 'mcp' and not s.get('oauth') and (self._key(n) or s.get('key_optional'))]
        if usable:
            names = ', '.join(usable)
            specs += [
                {'name': 'mcp_list_tools', 'description': 'MCP: list the tools of a server with their input schemas. Servers: ' + names,
                 'params': {'server': 'server name'}, 'risk': 'costly', 'always_confirm': True, 'permission': 'network',
                 'fn': guarded(lambda a: json.dumps([{'name': t.get('name'), 'description': (t.get('description') or '')[:200],
                                                       'input': t.get('inputSchema', {}).get('properties', {})}
                                                      for t in self.mcp(str(a.get('server', ''))).list_tools()], ensure_ascii=False))},
                {'name': 'mcp_call', 'description': 'MCP: call one tool of a server. Use mcp_list_tools first to see its arguments. Servers: ' + names,
                 'params': {'server': 'server name', 'tool': 'tool name', 'arguments': 'JSON object text'}, 'risk': 'costly', 'always_confirm': True, 'permission': 'network',
                 'fn': guarded(lambda a: self.mcp(str(a.get('server', ''))).call_tool(str(a.get('tool', '')), _json_args(a.get('arguments'))))},
            ]
        if _playwright_available():
            if self._browser_agent is None:
                try:
                    from loky_browser_agent import LUNABrowserAgent
                    self._browser_agent = LUNABrowserAgent(
                        authorize=self._authorize_browser_tool
                    )
                except Exception as exc:
                    raise IntegrationError(
                        f'تعذر تهيئة وكيل المتصفح ({type(exc).__name__}).'
                    ) from None
            specs.extend(self._browser_agent.tool_specs())
        return specs

    def close(self) -> None:
        """Release cached integration sessions and the isolated browser worker."""
        for client in list(self._mcp.values()):
            try:
                close = getattr(client, 'close', None)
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
)
HTTP_HEADER_NAME_RE = re.compile(r"^[!#$%&'*+.^_`|~0-9A-Za-z-]{1,128}$")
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
def _validate_mcp_url(url: str) -> str:
    value = str(url or "").strip()
    if not value or any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise IntegrationError("عنوان خادم MCP غير صالح.")
    try:
        parsed = urlparse(value)
        raw_hostname = (parsed.hostname or "").lower()
        _ = parsed.port
    except ValueError:
        raise IntegrationError("عنوان خادم MCP غير صالح.") from None
    if (
        not raw_hostname
        or raw_hostname.endswith("..")
        or parsed.username is not None
        or parsed.password is not None
        or parsed.fragment
    ):
        raise IntegrationError("عنوان MCP يجب ألا يتضمن بيانات دخول أو fragment.")
    hostname = raw_hostname[:-1] if raw_hostname.endswith(".") else raw_hostname
    scheme = parsed.scheme.lower()
    local_http = scheme == "http" and hostname in LOCAL_MCP_HOSTS
    if scheme == "http" and not local_http:
        raise IntegrationError("خادم MCP البعيد يجب أن يستخدم HTTPS؛ HTTP مسموح على localhost فقط.")
    if scheme != "https" and not local_http:
        raise IntegrationError("خادم MCP البعيد يجب أن يستخدم HTTPS؛ HTTP مسموح على localhost فقط.")

    if scheme == "https":
        try:
            address = ipaddress.ip_address(hostname)
        except ValueError:
            try:
                ascii_hostname = hostname.encode("idna").decode("ascii").lower()
            except UnicodeError:
                raise IntegrationError("اسم مضيف MCP غير صالح.") from None
            is_internal_name = (
                ascii_hostname == "localhost"
                or any(
                    ascii_hostname.endswith(suffix)
                    for suffix in NON_PUBLIC_MCP_SUFFIXES
                )
            )
            # Reject legacy numeric IPv4 spellings (for example 127.1,
            # 2130706433 or 0x7f000001) as well as single-label hostnames.
            if (
                is_internal_name
                or "." not in ascii_hostname
                or LEGACY_IP_RE.fullmatch(ascii_hostname)
                or not DNS_HOST_RE.fullmatch(ascii_hostname)
            ):
                raise IntegrationError(
                    "عنوان MCP عبر HTTPS يجب أن يستخدم اسم مضيف عام، وليس عنوانًا محليًا أو داخليًا."
                )
        else:
            if not address.is_global:
                raise IntegrationError(
                    "عناوين IP الخاصة أو المحلية أو المحجوزة غير مسموح بها لخادم MCP البعيد."
                )
    return value


def _model_payload(value: Any) -> dict:
    if isinstance(value, dict):
        return value
    dump = getattr(value, "model_dump", None)
    if callable(dump):
        try:
            result = dump(mode="json", by_alias=True, exclude_none=True)
            return result if isinstance(result, dict) else {}
        except Exception:
            return {}
    return {}


class MCPClient:
    """LUNA adapter over the official MCP SDK with modern/legacy negotiation."""

    def __init__(
        self,
        url: str,
        headers: dict | None = None,
        timeout: float = 25,
        secrets: list[str] | None = None,
        authorize: Callable[[str], Any] | None = None,
    ):
        self.url = _validate_mcp_url(url)
        self.headers: dict[str, str] = {}
        reserved_headers = {"host", "content-length", "transfer-encoding", "connection"}
        for raw_name, raw_value in dict(headers or {}).items():
            name, value = str(raw_name), str(raw_value)
            if not HTTP_HEADER_NAME_RE.fullmatch(name) or name.lower() in reserved_headers:
                raise IntegrationError("اسم ترويسة HTTP غير صالح لإعداد خادم MCP.")
            if len(value) > 8192 or any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
                raise IntegrationError("قيمة ترويسة HTTP غير صالحة أو أطول من الحد المسموح.")
            self.headers[name] = value
        self.timeout = max(2.0, min(float(timeout), 120.0))
        self.secrets = [str(item) for item in (secrets or []) if item]
        self.authorize = authorize

    def _authorize(self, operation: str) -> None:
        description = f"MCP endpoint operation: {operation}"
        try:
            if self.authorize is None:
                import luna_gate
                luna_gate.require("network", description, origin="agent")
                return
            if self.authorize(operation) is False:
                raise PermissionError("network authorization denied")
        except Exception as exc:
            raise IntegrationError(
                f"تم رفض اتصال MCP بواسطة بوابة صلاحيات الشبكة ({type(exc).__name__})."
            ) from None

    @asynccontextmanager
    async def _build_client(self):
        try:
            import httpx2
            from mcp import Client
            from mcp.client.streamable_http import streamable_http_client
        except ImportError:
            raise IntegrationError("مكتبة MCP الرسمية غير مثبتة؛ ثبّت متطلبات المشروع ثم أعد المحاولة.") from None
        timeout = httpx2.Timeout(
            connect=self.timeout,
            read=max(self.timeout, 90.0),
            write=self.timeout,
            pool=self.timeout,
        )
        async with httpx2.AsyncClient(
            headers=self.headers,
            timeout=timeout,
            follow_redirects=False,
        ) as http_client:
            transport = streamable_http_client(
                self.url,
                http_client=http_client,
                max_sse_event_size=MAX_MCP_SSE_EVENT_BYTES,
            )
            async with Client(
                transport,
                mode="auto",
                read_timeout_seconds=max(self.timeout, 90.0),
            ) as client:
                yield client

    def _run(self, operation: str, callback: Callable[[Any], Any]) -> Any:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            pass
        else:
            raise IntegrationError("استدعاء MCP المتزامن لا يعمل داخل event loop قائم؛ استخدم عاملًا خلفيًا.")
        self._authorize(operation)

        async def execute():
            async with self._build_client() as client:
                return await callback(client)

        try:
            return asyncio.run(execute())
        except IntegrationError:
            raise
        except Exception as exc:
            detail = _scrub(f"{type(exc).__name__}: {exc}", self.secrets)
            raise IntegrationError("تعذر إكمال طلب MCP: " + _clip(detail, 350)) from None

    def list_tools(self) -> list[dict]:
        async def fetch_all(client):
            rows: list[dict] = []
            cursor = None
            for _ in range(10):
                page = await client.list_tools(cursor=cursor)
                page_payload = _model_payload(page)
                page_tools = getattr(page, "tools", None)
                if page_tools is None:
                    page_tools = page_payload.get("tools", [])
                for tool in page_tools or []:
                    item = _model_payload(tool)
                    if item:
                        rows.append(item)
                    if len(rows) >= MAX_MCP_TOOLS:
                        return rows[:MAX_MCP_TOOLS]
                cursor = getattr(page, "next_cursor", None) or page_payload.get("nextCursor")
                if not cursor:
                    break
            return rows[:MAX_MCP_TOOLS]
        return self._run("tools/list", fetch_all)

    def call_tool(self, name: str, arguments: dict | None = None) -> str:
        tool_name = str(name or "").strip()
        if not tool_name or len(tool_name) > 256 or any(ord(ch) < 32 for ch in tool_name):
            raise IntegrationError("اسم أداة MCP غير صالح.")
        if arguments is not None and not isinstance(arguments, dict):
            raise IntegrationError("وسائط أداة MCP يجب أن تكون كائن JSON.")
        params = dict(arguments or {})

        async def invoke(client):
            return await client.call_tool(tool_name, params)

        result = self._run("tools/call:" + tool_name, invoke)
        payload = _model_payload(result)
        parts = [
            str(item.get("text", ""))
            for item in payload.get("content", [])
            if isinstance(item, dict) and item.get("type") == "text" and item.get("text")
        ]
        output = "\n".join(parts)
        if not output:
            structured = payload.get("structuredContent", payload.get("structured_content"))
            output = json.dumps(structured if structured is not None else payload, ensure_ascii=False)
        output = _scrub(output, self.secrets)
        if payload.get("isError", payload.get("is_error", getattr(result, "is_error", False))):
            raise IntegrationError("أداة MCP أعادت خطأ: " + _clip(output, 400))
        return _clip(output)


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
    """Load opt-in MCP endpoints from integrations.json; credentials remain environment-only."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    rows = data.get("servers", []) if isinstance(data, dict) else []
    if not isinstance(rows, list):
        return {}
    out = {}
    for item in rows:
        if not isinstance(item, dict):
            continue
        raw_name = str(item.get("name", "")).strip().lower()
        name = re.sub(r"[^a-z0-9_-]", "", raw_name)
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,39}", name or "") or name in PRESETS:
            continue
        url = str(item.get("url", "")).strip()
        try:
            _validate_mcp_url(url)
        except IntegrationError:
            continue
        key_env = str(item.get("key_env", "")).strip()
        if key_env and not ENV_NAME_RE.fullmatch(key_env):
            continue
        key_header = str(item.get("key_header", "Authorization")).strip()
        key_prefix = str(item.get("key_prefix", "Bearer "))
        if not HTTP_HEADER_NAME_RE.fullmatch(key_header):
            continue
        if len(key_prefix) > 32 or any(ord(ch) < 32 or ord(ch) == 127 for ch in key_prefix):
            continue
        out[name] = {
            "label": str(item.get("label") or name)[:80],
            "kind": "mcp",
            "url": url,
            "key_env": key_env,
            "key_header": key_header,
            "key_prefix": key_prefix,
            "key_optional": not bool(key_env),
            "help": "خادم MCP مخصص من integrations.json.",
        }
    return out

def _playwright_available() -> bool:
    try:
        return importlib.util.find_spec('playwright') is not None
    except (ImportError, ValueError):
        return False


class IntegrationHub:
    """Single entry point used by the UI and the agent."""

    def __init__(
        self,
        env=None,
        session=None,
        custom_path: Path | str | None = None,
        network_authorizer: Callable[[str, str], Any] | None = None,
    ):
        self.env = os.environ if env is None else env
        self.session = session
        self.network_authorizer = network_authorizer
        self.specs = dict(PRESETS)
        if custom_path:
            self.specs.update(load_custom_servers(custom_path))
        self._mcp: dict[str, MCPClient] = {}
        self._google_calendar_client = None
        self._browser_agent = None


    def _google_calendar_client_file(self) -> Path | None:
        value = str(self.env.get("LUNA_GOOGLE_OAUTH_CLIENT_FILE", "") or "").strip().strip('"')
        return Path(value).expanduser() if value else None

    def _google_calendar_token_file(self) -> Path:
        value = str(self.env.get("LUNA_GOOGLE_TOKEN_FILE", "") or "").strip().strip('"')
        if value:
            return Path(value).expanduser()
        if os.name == "nt" and self.env.get("LOCALAPPDATA"):
            root = Path(str(self.env.get("LOCALAPPDATA")))
        elif self.env.get("XDG_CONFIG_HOME"):
            root = Path(str(self.env.get("XDG_CONFIG_HOME")))
        else:
            root = Path.home() / ".config"
        return root / "luna-master" / "google_calendar_token.json"

    def google_calendar(self):
        client_file = self._google_calendar_client_file()
        if client_file is None or not client_file.is_file():
            raise IntegrationError(
                "ملف Google OAuth Desktop Client غير مضبوط. اضبط LUNA_GOOGLE_OAUTH_CLIENT_FILE في .env."
            )
        if self._google_calendar_client is None:
            try:
                from luna_google_calendar import GoogleCalendarClient
                self._google_calendar_client = GoogleCalendarClient(
                    client_file,
                    self._google_calendar_token_file(),
                    authorize=self._authorize_google_calendar,
                )
            except Exception as exc:
                raise IntegrationError(
                    f"تعذر تجهيز Google Calendar ({type(exc).__name__})."
                ) from None
        return self._google_calendar_client

    def _authorize_google_calendar(self, operation: str) -> None:
        description = f"Google Calendar: {operation}"
        try:
            if self.network_authorizer is not None:
                result = self.network_authorizer("google_calendar", operation)
                if result is False:
                    raise PermissionError("network authorization denied")
            else:
                import luna_gate
                luna_gate.require("network", description, origin="agent")
        except Exception as exc:
            raise IntegrationError(
                f"تم رفض الوصول إلى Google Calendar ({type(exc).__name__})."
            ) from None

    def _key(self, name: str) -> str:
        return (self.env.get(self.specs[name].get('key_env', ''), '') or '').strip()

    def status(self) -> list[dict]:
        rows = []
        for name, spec in self.specs.items():
            if spec.get('oauth'):
                state, detail = 'unsupported', spec['help']
            elif self._key(name) or spec.get('key_optional'):
                state, detail = 'ready', 'جاهز للاستخدام' + ('' if self._key(name) else ' (بدون مفتاح)')
            else:
                state, detail = 'missing_key', spec['help']
            rows.append({'name': name, 'label': spec['label'], 'kind': spec['kind'], 'state': state, 'detail': detail})
        calendar_file = self._google_calendar_client_file()
        calendar_ready = bool(calendar_file and calendar_file.is_file())
        rows.append({
            "name": "google_calendar",
            "label": "Google Calendar (read-only)",
            "kind": "oauth",
            "state": "ready" if calendar_ready else "needs_setup",
            "detail": (
                "ملف OAuth موجود؛ اختبار الاتصال سيطلب موافقة الشبكة ويفتح Google OAuth عند أول دخول."
                if calendar_ready else
                "أنشئ OAuth Client من نوع Desktop App واضبط LUNA_GOOGLE_OAUTH_CLIENT_FILE في .env."
            ),
        })
        browser_ready = _playwright_available()
        rows.append({
            'name': 'browser_agent',
            'label': 'LUNA Browser Agent (isolated Chromium)',
            'kind': 'local',
            'state': 'ready' if browser_ready else 'needs_setup',
            'detail': (
                'Playwright موجود. يستخدم ملف متصفح منفصلًا عن Chrome الشخصي، وقد يحتاج تثبيت Chromium.'
                if browser_ready else
                'ثبّت Playwright الاختياري ثم نفّذ: python -m playwright install chromium.'
            ),
        })
        return rows

    def github(self) -> GitHubClient:
        if not self._key('github'):
            raise IntegrationError(self.specs['github']['help'])
        return GitHubClient(self._key('github'), self.session)

    def _authorize_browser_tool(self, tool_name: str, description: str) -> None:
        """Require the exact one-use browser approval granted by ToolAgent."""
        try:
            from loky_agent_loop import central_permission_description
            import luna_gate
            detail = central_permission_description(tool_name, description)
            luna_gate.require('browser', detail, origin='agent')
        except Exception as exc:
            raise IntegrationError(
                f'تم رفض إجراء المتصفح بواسطة بوابة الصلاحيات المركزية ({type(exc).__name__}).'
            ) from None

    def _authorize_mcp(self, name: str, operation: str) -> None:
        description = f"MCP server {name}: {operation}"
        try:
            if self.network_authorizer is not None:
                result = self.network_authorizer(name, operation)
                if result is False:
                    raise PermissionError("network authorization denied")
            else:
                import luna_gate
                luna_gate.require("network", description, origin="agent")
        except Exception as exc:
            raise IntegrationError(
                f"تم رفض اتصال MCP بخادم {name} بواسطة بوابة صلاحيات الشبكة ({type(exc).__name__})."
            ) from None

    def mcp(self, name: str) -> MCPClient:
        spec = self.specs.get(name)
        if not spec or spec["kind"] != "mcp":
            raise IntegrationError("خادم MCP غير معروف: %s" % name)
        if spec.get("oauth"):
            raise IntegrationError(spec["help"])
        if name not in self._mcp:
            key = self._key(name)
            if not key and not spec.get("key_optional"):
                raise IntegrationError(spec["help"])
            headers = {spec["key_header"]: spec.get("key_prefix", "") + key} if key and spec.get("key_header") else {}
            self._mcp[name] = MCPClient(
                spec["url"],
                headers,
                secrets=[key],
                authorize=lambda operation, server=name: self._authorize_mcp(server, operation),
            )
        return self._mcp[name]


    def test(self, name: str) -> str:
        """Live connection test used by the UI's "test" button."""
        if name == 'browser_agent':
            if not _playwright_available():
                raise IntegrationError(
                    'Playwright غير مثبت. ثبّت requirements-optional.txt ثم نفّذ: '
                    'python -m playwright install chromium.'
                )
            return (
                'اعتماد Playwright موجود. سيبدأ أول أمر متصفح جلسة Chromium منفصلة '
                'داخل ملف LUNA المحلي؛ لا يتم استخدام ملف Chrome الشخصي.'
            )
        if name == "google_calendar":
            client_file = self._google_calendar_client_file()
            if not str(client_file) or not client_file.is_file():
                raise IntegrationError(
                    "أضف ملف OAuth Desktop Client واضبط LUNA_GOOGLE_OAUTH_CLIENT_FILE أولًا."
                )
            result = self.google_calendar().list_upcoming(days=1, max_results=1)
            return (
                "اتصال Google Calendar ناجح بصلاحية قراءة فقط. "
                f"عدد الأحداث خلال الـ24 ساعة القادمة: {result.get('count', 0)}."
            )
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
                except Exception as exc:
                    return 'تعذر التنفيذ (%s).' % type(exc).__name__
            return run

        specs: list[dict] = []
        calendar_file = self._google_calendar_client_file()
        if calendar_file is not None and calendar_file.is_file():
            specs += [
                {
                    "name": "google_calendar_upcoming",
                    "description": (
                        "Read upcoming events from the user's primary Google Calendar. "
                        "Read-only OAuth scope; requires an explicit user approval before network access."
                    ),
                    "params": {"days": "1-90 days ahead", "max_results": "1-50 events"},
                    "risk": "costly", "always_confirm": True, "permission": "network",
                    "fn": guarded(lambda a: json.dumps(
                        self.google_calendar().list_upcoming(
                            int(a.get("days", 7)), int(a.get("max_results", 10))
                        ), ensure_ascii=False, indent=1
                    )),
                },
                {
                    "name": "google_calendar_range",
                    "description": (
                        "Read events from a specific timezone-aware ISO 8601 date-time range "
                        "in the primary Google Calendar. This tool cannot create or modify events."
                    ),
                    "params": {
                        "start": "ISO 8601 date-time with timezone, e.g. 2026-12-05T09:00:00+02:00",
                        "end": "ISO 8601 date-time with timezone",
                        "max_results": "1-50 events",
                    },
                    "risk": "costly", "always_confirm": True, "permission": "network",
                    "fn": guarded(lambda a: json.dumps(
                        self.google_calendar().list_events(
                            str(a.get("start", "")), str(a.get("end", "")),
                            max_results=int(a.get("max_results", 25)),
                        ), ensure_ascii=False, indent=1
                    )),
                },
            ]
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
                  if s['kind'] == 'mcp' and not s.get('oauth') and (self._key(n) or s.get('key_optional'))]
        if usable:
            names = ', '.join(usable)
            specs += [
                {'name': 'mcp_list_tools', 'description': 'MCP: list the tools of a server with their input schemas. Servers: ' + names,
                 'params': {'server': 'server name'}, 'risk': 'costly', 'always_confirm': True, 'permission': 'network',
                 'fn': guarded(lambda a: json.dumps([{'name': t.get('name'), 'description': (t.get('description') or '')[:200],
                                                       'input': t.get('inputSchema', {}).get('properties', {})}
                                                      for t in self.mcp(str(a.get('server', ''))).list_tools()], ensure_ascii=False))},
                {'name': 'mcp_call', 'description': 'MCP: call one tool of a server. Use mcp_list_tools first to see its arguments. Servers: ' + names,
                 'params': {'server': 'server name', 'tool': 'tool name', 'arguments': 'JSON object text'}, 'risk': 'costly', 'always_confirm': True, 'permission': 'network',
                 'fn': guarded(lambda a: self.mcp(str(a.get('server', ''))).call_tool(str(a.get('tool', '')), _json_args(a.get('arguments'))))},
            ]
        if _playwright_available():
            if self._browser_agent is None:
                try:
                    from loky_browser_agent import LUNABrowserAgent
                    self._browser_agent = LUNABrowserAgent(
                        authorize=self._authorize_browser_tool
                    )
                except Exception as exc:
                    raise IntegrationError(
                        f'تعذر تهيئة وكيل المتصفح ({type(exc).__name__}).'
                    ) from None
            specs.extend(self._browser_agent.tool_specs())
        return specs

    def close(self) -> None:
        """Release cached integration sessions and the isolated browser worker."""
        for client in list(self._mcp.values()):
            try:
                close = getattr(client, 'close', None)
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
