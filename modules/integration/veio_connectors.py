# -*- coding: utf-8 -*-
"""مركز التكاملات الموحد — Universal Integration Hub (طبقة فوق الموجود لا بديلًا).

ما هو موجود بالفعل ولا يجب بناؤه من الصفر (تقرير Proactive Core §12):
- `luna_integrations.IntegrationHub`: عملاء GitHub REST وMCP وA2A وتقويم Google.
- `integration/mcp_client.py`: عميل MCP عبر stdio.

ما تضيفه هذه الوحدة:
- عقد `ConnectorProvider` موحد لكل مصدر تكامل (كتالوج + أفعال + مشغلات).
- `AppCatalog` / `ActionRegistry` / `TriggerRegistry` قابلة للبحث.
- `ConnectionManager`: سجلات اتصال لكل (مزود، حساب) — مراجع رموز لا أسرار
  خام؛ الإبطال فوري؛ لا يظهر سر أبدًا في السجلات أو الوصف.
- `McpConnectorProvider`: يغلّف أي عميل MCP قائم (list_tools/call_tool) في
  العقد الموحد — بلا شبكة هنا.
- `call_action` **يفشل مغلقًا** بدون دالة تصريح محقونة (من luna_gate) —
  لا يتجاوز بوابة الصلاحيات المركزية أبدًا.
- `RateLimiter` + `retry_with_backoff` باحترام حدود المزود.
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable

from modules.foundation.secrets import scrub_text
from modules.foundation.outbound_guard import find_outbound_secrets

MAX_ACTION_ARGS_CHARS = 4000
MAX_ACTION_ARGUMENT_BYTES = 128_000
MAX_CATALOG_ROWS = 2000


class ConnectorError(RuntimeError):
    pass


# --- العقود -------------------------------------------------------------------

@dataclass
class ConnectorAction:
    """فعل واحد في موصل — الصلاحية المطلوبة ووصف مخاطرها إلزاميان."""
    provider: str
    name: str
    description: str = ''
    permission: str = 'network'        # أحد PERMISSION_LEVELS (تتحققها البوابة)
    destructive: bool = False          # كتابة/حذف/إرسال — يمر عبر صندوق الموافقات
    input_schema: dict = field(default_factory=dict)

    def describe(self, args: Any = None) -> str:
        """وصف ثابت لا يكشف الوسائط ويربط الموافقة ببصمة JSON الكاملة."""
        try:
            payload = json.dumps(
                args, ensure_ascii=False, sort_keys=True,
                separators=(',', ':'), allow_nan=False,
            ).encode('utf-8')
        except (TypeError, ValueError, UnicodeError):
            raise ConnectorError('connector arguments must be finite, serializable JSON') from None
        if len(payload) > MAX_ACTION_ARGUMENT_BYTES:
            raise ConnectorError('connector arguments exceed the 128 KiB safety limit')
        digest = hashlib.sha256(payload).hexdigest()
        return f'{self.provider}.{self.name} arguments_sha256={digest}'


@dataclass
class ConnectorTrigger:
    """مشغل واحد — نوعه 'webhook' أو 'poll' أو 'push' مع تجديد اشتراك."""
    provider: str
    name: str
    kind: str = 'poll'                 # webhook | poll | push
    description: str = ''

    def __post_init__(self):
        if self.kind not in ('webhook', 'poll', 'push'):
            raise ConnectorError(f'unknown trigger kind: {self.kind!r}')


class ConnectorProvider:
    """عقد موحد — كل مزود تكامل (مدمج أو MCP أو سحابي) يطبقه."""

    id: str = ''
    display_name: str = ''

    def app_catalog(self) -> list[dict]:
        return []

    def actions(self) -> list[ConnectorAction]:
        return []

    def triggers(self) -> list[ConnectorTrigger]:
        return []

    def call_action(self, action: str, args: Any, connection: dict | None) -> str:
        raise NotImplementedError('provider must implement call_action')


class McpConnectorProvider(ConnectorProvider):
    """يغلّف عميل MCP قائم في العقد الموحد — بلا استيراد شبكة هنا.

    العميل المتوقع (duck-typed): list_tools() → قائمة قواميس بأسماء/أوصاف،
    call_tool(name, args) → نص. لا يتصل بالشبكة في هذه الطبقة إطلاقًا.
    """

    def __init__(self, client: Any, provider_id: str = 'mcp',
                 display_name: str = 'MCP Server'):
        if client is None or not hasattr(client, 'call_tool'):
            raise ConnectorError('McpConnectorProvider requires a client with call_tool()')
        self._client = client
        self.id = str(provider_id or 'mcp')[:40]
        self.display_name = str(display_name or 'MCP Server')[:80]
        self._catalog_cache: list[dict] | None = None

    def app_catalog(self) -> list[dict]:
        if self._catalog_cache is not None:
            return [dict(row) for row in self._catalog_cache]
        tools = []
        try:
            raw = self._client.list_tools()
        except Exception:
            raw = []
        for tool in (raw or [])[:MAX_CATALOG_ROWS]:
            if isinstance(tool, dict):
                tools.append({
                    'app': str(tool.get('name', ''))[:80],
                    'description': scrub_text(str(tool.get('description', '')), max_chars=200),
                    'provider': self.id,
                })
        self._catalog_cache = tools
        return tools

    def actions(self) -> list[ConnectorAction]:
        result = []
        for tool in self.app_catalog():
            result.append(ConnectorAction(
                provider=self.id, name=tool['app'],
                description=tool['description'],
                permission='network', destructive=True))
        return result

    def call_action(self, action: str, args: Any, connection: dict | None) -> str:
        # The hub authorizes the exact payload before invoking this method.
        # McpClient also gates direct calls, so use its internal hub-only path
        # to avoid consuming the same one-shot approval a second time.
        try:
            from modules.integration.mcp_client import McpClient
        except ImportError:
            McpClient = ()
        if McpClient and isinstance(self._client, McpClient):
            output = self._client._call_tool_after_hub_authorization(str(action), args)
        else:
            output = self._client.call_tool(str(action), args)
        return scrub_text(str(output), max_chars=MAX_ACTION_ARGS_CHARS)


# --- السجلات والاتصالات ---------------------------------------------------------

class AppCatalog:
    """كتالوج تطبيقات قابل للبحث — يجمّع كتالوجات المزودين المسجلين."""

    def __init__(self):
        self._lock = threading.RLock()
        self._rows: list[dict] = []

    def reload_from_providers(self, providers: list[ConnectorProvider]) -> int:
        rows: list[dict] = []
        for provider in providers:
            for entry in provider.app_catalog():
                rows.append({
                    'app': str(entry.get('app', ''))[:80],
                    'description': str(entry.get('description', ''))[:200],
                    'provider': str(entry.get('provider', provider.id))[:40],
                })
        with self._lock:
            self._rows = rows[:MAX_CATALOG_ROWS]
            return len(self._rows)

    def search(self, query: str = '', provider: str = '') -> list[dict]:
        needle = str(query or '').strip().casefold()
        want = str(provider or '').strip().casefold()
        with self._lock:
            rows = list(self._rows)
        if not needle and not want:
            return rows
        result = []
        for row in rows:
            if want and row['provider'].casefold() != want:
                continue
            haystack = f"{row['app']} {row['description']} {row['provider']}".casefold()
            if needle and needle not in haystack:
                continue
            result.append(row)
        return result

    def count(self) -> int:
        with self._lock:
            return len(self._rows)


class ActionRegistry:
    """سجل الأفعال — كل فعل مسجل بوصفه وصلاحيته ومخاطره قبل أن يُستدعى."""

    def __init__(self):
        self._lock = threading.RLock()
        self._actions: dict[tuple[str, str], ConnectorAction] = {}

    def register(self, action: ConnectorAction) -> None:
        if not action.provider or not action.name:
            raise ConnectorError('action requires provider and name')
        with self._lock:
            self._actions[(action.provider, action.name)] = action

    def register_provider(self, provider: ConnectorProvider) -> int:
        count = 0
        for action in provider.actions():
            self.register(action)
            count += 1
        return count

    def get(self, provider: str, name: str) -> ConnectorAction | None:
        with self._lock:
            return self._actions.get((str(provider), str(name)))

    def list(self, destructive: bool | None = None) -> list[ConnectorAction]:
        with self._lock:
            actions = list(self._actions.values())
        if destructive is None:
            return actions
        return [a for a in actions if bool(a.destructive) == destructive]

    def count(self) -> int:
        with self._lock:
            return len(self._actions)


class TriggerRegistry:
    """سجل المشغلات — اشتراكات الأحداث القادمة من التطبيقات (P1: توصيل فعلي)."""

    def __init__(self):
        self._lock = threading.RLock()
        self._triggers: dict[tuple[str, str], ConnectorTrigger] = {}

    def register(self, trigger: ConnectorTrigger) -> None:
        with self._lock:
            self._triggers[(trigger.provider, trigger.name)] = trigger

    def register_provider(self, provider: ConnectorProvider) -> int:
        count = 0
        for trigger in provider.triggers():
            self.register(trigger)
            count += 1
        return count

    def list(self, kind: str | None = None) -> list[ConnectorTrigger]:
        with self._lock:
            rows = list(self._triggers.values())
        if kind:
            rows = [t for t in rows if t.kind == kind]
        return rows


@dataclass
class Connection:
    """اتصال حساب واحد — مرجع رمز لا رمز خام؛ الحالة قابلة للإبطال فورًا."""
    provider: str
    account: str
    scopes: tuple = ()
    status: str = 'connected'          # connected | revoked
    token_ref: str = ''                # مرجع إلى مخزن الأسرار — لا قيمة سرية هنا
    connected_at: str = ''
    revoked_at: str = ''
    revoked_reason: str = ''

    def to_dict(self) -> dict:
        return {
            'provider': self.provider, 'account': self.account,
            'scopes': list(self.scopes), 'status': self.status,
            'token_ref': self.token_ref, 'connected_at': self.connected_at,
            'revoked_at': self.revoked_at, 'revoked_reason': self.revoked_reason,
        }


class ConnectionManager:
    """إدارة اتصالات الحسابات — بلا أسرار خام في الذاكرة أو السجلات."""

    def __init__(self):
        self._lock = threading.RLock()
        self._connections: dict[tuple[str, str], Connection] = {}

    @staticmethod
    def _key(provider: str, account: str) -> tuple[str, str]:
        if not str(provider or '').strip() or not str(account or '').strip():
            raise ConnectorError('provider and account are required')
        return (str(provider).strip().lower()[:40], str(account).strip().lower()[:200])

    def connect(self, *, provider: str, account: str, scopes: tuple = (),
                token_ref: str = '') -> dict:
        key = self._key(provider, account)
        conn = Connection(
            provider=key[0], account=key[1],
            scopes=tuple(str(s)[:100] for s in (scopes or ())),
            status='connected',
            token_ref=str(token_ref or '')[:200],
            connected_at=time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime()))
        with self._lock:
            self._connections[key] = conn
            return conn.to_dict()

    def get(self, provider: str, account: str) -> dict | None:
        with self._lock:
            conn = self._connections.get(self._key(provider, account))
            if conn is None or conn.status != 'connected':
                return None
            return conn.to_dict()

    def revoke(self, provider: str, account: str, reason: str = '') -> bool:
        key = self._key(provider, account)
        with self._lock:
            conn = self._connections.get(key)
            if conn is None or conn.status != 'connected':
                return False
            conn.status = 'revoked'
            conn.revoked_at = time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime())
            conn.revoked_reason = str(reason or 'user requested')[:200]
            conn.token_ref = ''      # إبطال المرجع مع الاتصال — لا رمز يتيم
            return True

    def list(self, provider: str = '') -> list[dict]:
        with self._lock:
            rows = [c.to_dict() for c in self._connections.values()
                    if not provider or c.provider == str(provider).strip().lower()]
        rows.sort(key=lambda d: (d['provider'], d['account']))
        return rows


class RateLimiter:
    """حد معدل لنافذة زمنية — احترام حدود المزود قبل إرسال أي فعل."""

    def __init__(self, max_calls: int, window_seconds: float):
        if not 1 <= int(max_calls) <= 100000 or not 0.1 <= float(window_seconds) <= 3600:
            raise ConnectorError('invalid rate limit parameters')
        self._max = int(max_calls)
        self._window = float(window_seconds)
        self._lock = threading.Lock()
        self._timestamps: list[float] = []

    def acquire(self, now: float | None = None) -> bool:
        moment = time.monotonic() if now is None else float(now)
        with self._lock:
            self._timestamps = [t for t in self._timestamps if moment - t < self._window]
            if len(self._timestamps) >= self._max:
                return False
            self._timestamps.append(moment)
            return True


def retry_with_backoff(func: Callable[[], str], *, max_attempts: int = 3,
                       base_delay: float = 0.2, sleep: Callable[[float], None] = time.sleep) -> str:
    """إعادة محاولة أُسّية للأخطاء المؤقتة فقط — الأخطاء النهائية لا تُعاد.

    final (ValueError/KeyError/TypeError) = خطأ برمجي أو رفض — لا إعادة.
    temporary (RuntimeError/ConnectionError/TimeoutError/OSError) = تُعاد.
    """
    attempts = max(1, min(int(max_attempts), 10))
    delay = max(0.01, float(base_delay))
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            return func()
        except (ValueError, KeyError, TypeError) as exc:
            raise ConnectorError(f'final failure (no retry): {exc}') from exc
        except (RuntimeError, ConnectionError, TimeoutError, OSError) as exc:
            last_error = exc
            if attempt < attempts:
                sleep(delay)
                delay *= 2
    raise ConnectorError(f'all {attempts} attempts failed: {last_error}') from last_error


# --- الواجهة الموحدة ------------------------------------------------------------

class VeioIntegrationHub:
    """الواجهة الموحدة فوق المزودين — بوابة الصلاحيات إلزامية في كل استدعاء فعل.

    - `authorize` دالة محقونة من luna_gate (signature: authorize(permission, description)).
      غيابها = فشل مغلق: لا فعل خارجي بلا بوابة.
    - الأفعال غير المدمرة (قراءة) تمر بالبوابة مباشرة؛ المدمرة (كتابة/إرسال)
      تتطلب وصف فعل دقيقًا تُستخدمه طبقة أعلى لطلب موافقة من صندوق الموافقات
      ثم تمرر الموافقة عبر `authorize` نفسه.
    """

    def __init__(self, authorize: Callable[[str, str], None] | None = None):
        self.catalog = AppCatalog()
        self.actions = ActionRegistry()
        self.triggers = TriggerRegistry()
        self.connections = ConnectionManager()
        self._providers: dict[str, ConnectorProvider] = {}
        self._rate_limiters: dict[str, RateLimiter] = {}
        self._authorize = authorize
        self._lock = threading.RLock()

    def register_provider(self, provider: ConnectorProvider,
                          *, rate_limit: RateLimiter | None = None) -> dict:
        if provider is None or not getattr(provider, 'id', ''):
            raise ConnectorError('provider must have a non-empty id')
        with self._lock:
            self._providers[provider.id] = provider
            if rate_limit is not None:
                self._rate_limiters[provider.id] = rate_limit
        self.actions.register_provider(provider)
        self.triggers.register_provider(provider)
        count = self.catalog.reload_from_providers(list(self._providers.values()))
        return {'provider': provider.id, 'actions': self.actions.count(),
                'catalog_rows': count}

    def provider_ids(self) -> list[str]:
        with self._lock:
            return sorted(self._providers)

    def call_action(self, provider: str, name: str, args: Any = None,
                    *, account: str = '') -> str:
        """يستدعي فعلًا مسجلًا — البوابة أولًا ثم الحد ثم المزود. فشل مغلق."""
        action = self.actions.get(provider, name)
        if action is None:
            raise ConnectorError(f'unregistered action: {provider}.{name} — register first')
        # Inspect outbound arguments before asking for approval or invoking a provider.
        # The guard returns credential categories only; it never echoes matched values.
        findings = find_outbound_secrets(args)
        if findings:
            categories = ', '.join(findings)
            raise ConnectorError(
                f'outbound payload blocked by credential guard: {categories}'
            )
        if self._authorize is None:
            raise ConnectorError(
                'no authorization gate bound (authorize=None) — refusing fail-closed')
        description = action.describe(args)
        self._authorize(action.permission, description)
        with self._lock:
            limiter = self._rate_limiters.get(str(provider))
            prov = self._providers.get(str(provider))
        if limiter is not None and not limiter.acquire():
            raise ConnectorError(f'rate limit exceeded for provider {provider!r}')
        if prov is None:
            raise ConnectorError(f'provider {provider!r} not registered')
        connection = self.connections.get(provider, account) if account else None
        if account and connection is None:
            raise ConnectorError(
                f'no live connection for {provider}/{account} — connect or re-authorize')
        return prov.call_action(name, args, connection)
