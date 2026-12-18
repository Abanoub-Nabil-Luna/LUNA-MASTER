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
import os
import re
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from modules.foundation.secrets import scrub_text
from modules.foundation.outbound_guard import find_outbound_secrets

# صيغة نطاق الاتصال: بلا مسافات أو محارف تحكم (متسقة مع connection_policy._SCOPE_TOKEN).
_SCOPE_FORMAT = re.compile(r"^[^\x00-\x20\x7f]+$")
from modules.foundation.path_safety import has_reparse_component, path_lock

MAX_ACTION_ARGS_CHARS = 4000
MAX_ACTION_ARGUMENT_BYTES = 128_000
MAX_CATALOG_ROWS = 2000
MAX_CONNECTIONS = 1000
MAX_CONNECTION_SCOPES = 100
MAX_CONNECTION_STORE_BYTES = 512 * 1024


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
    """إدارة اتصالات الحسابات — ذاكرة افتراضية أو سجل محلي ذري لمراجع الـVault فقط.

    عند تمرير store_path تصبح الحالة دائمة بين عمليات VEIO. الملف لا يحتوي
    رموز OAuth أو أسرارًا خامًا؛ يخزّن token_ref فقط. كل تعديل يُعاد تحميله
    تحت قفل بين العمليات ثم يُكتب ذريًا قبل اعتماده في الذاكرة.
    """

    _STORE_SCHEMA_VERSION = 1
    _ROW_FIELDS = frozenset({
        'provider', 'account', 'scopes', 'status', 'token_ref',
        'connected_at', 'revoked_at', 'revoked_reason',
    })

    def __init__(self, store_path: str | Path | None = None):
        self._lock = threading.RLock()
        self._connections: dict[tuple[str, str], Connection] = {}
        self._store_path = Path(store_path).expanduser() if store_path is not None else None
        if self._store_path is not None:
            self._prepare_store_path()
            try:
                with path_lock(self._store_path):
                    self._connections = self._read_store_locked()
            except ConnectorError:
                raise
            except (OSError, RuntimeError, ValueError):
                raise ConnectorError('connection store could not be opened safely') from None

    @staticmethod
    def _key(provider: str, account: str) -> tuple[str, str]:
        if not str(provider or '').strip() or not str(account or '').strip():
            raise ConnectorError('provider and account are required')
        return (str(provider).strip().lower()[:40], str(account).strip().lower()[:200])

    @staticmethod
    def _utc_now() -> str:
        return time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime())

    @staticmethod
    def _copy_connections(
        rows: dict[tuple[str, str], Connection],
    ) -> dict[tuple[str, str], Connection]:
        return {
            key: Connection(
                provider=value.provider,
                account=value.account,
                scopes=tuple(value.scopes),
                status=value.status,
                token_ref=value.token_ref,
                connected_at=value.connected_at,
                revoked_at=value.revoked_at,
                revoked_reason=value.revoked_reason,
            )
            for key, value in rows.items()
        }

    def _prepare_store_path(self) -> None:
        path = self._store_path
        if path is None:
            return
        try:
            if has_reparse_component(path):
                raise ConnectorError('connection store path contains a redirected component')
            path.parent.mkdir(parents=True, exist_ok=True)
            if has_reparse_component(path.parent) or not path.parent.is_dir():
                raise ConnectorError('connection store parent is not a safe directory')
            if path.exists() and not path.is_file():
                raise ConnectorError('connection store target is not a regular file')
            if path.resolve(strict=False).parent != path.parent.resolve(strict=True):
                raise ConnectorError('connection store path escapes its parent directory')
            if has_reparse_component(path):
                raise ConnectorError('connection store path contains a redirected component')
        except ConnectorError:
            raise
        except (OSError, RuntimeError, ValueError):
            raise ConnectorError('connection store path could not be validated safely') from None

    @staticmethod
    def _validate_timestamp(value: object, *, required: bool) -> str:
        if type(value) is not str or len(value) > 80:
            raise ConnectorError('connection store contains an invalid timestamp')
        if not value and not required:
            return ''
        if not value:
            raise ConnectorError('connection store contains a missing timestamp')
        try:
            parsed = time.strptime(value, '%Y-%m-%dT%H:%M:%S+00:00')
        except (TypeError, ValueError, OverflowError):
            raise ConnectorError('connection store contains an invalid timestamp') from None
        normalized = time.strftime('%Y-%m-%dT%H:%M:%S+00:00', parsed)
        if normalized != value:
            raise ConnectorError('connection store contains a non-canonical timestamp')
        return normalized

    def _decode_connection(self, raw: object) -> Connection:
        if type(raw) is not dict or set(raw) != self._ROW_FIELDS:
            raise ConnectorError('connection store contains an invalid record')
        provider = raw.get('provider')
        account = raw.get('account')
        scopes = raw.get('scopes')
        status = raw.get('status')
        token_ref = raw.get('token_ref')
        revoked_reason = raw.get('revoked_reason')
        if type(provider) is not str or type(account) is not str:
            raise ConnectorError('connection store contains invalid account identity')
        key = self._key(provider, account)
        if key != (provider, account):
            raise ConnectorError('connection store contains a non-canonical account identity')
        if type(scopes) is not list or len(scopes) > MAX_CONNECTION_SCOPES:
            raise ConnectorError('connection store contains invalid scopes')
        if any(type(scope) is not str or not scope.strip() or len(scope) > 100
               or _SCOPE_FORMAT.fullmatch(scope) is None
               for scope in scopes):
            raise ConnectorError('connection store contains invalid scopes')
        if len(scopes) != len(set(scopes)):
            raise ConnectorError('connection store contains duplicate scopes')
        if type(status) is not str or status not in ('connected', 'revoked'):
            raise ConnectorError('connection store contains an invalid status')
        if type(token_ref) is not str or len(token_ref) > 200:
            raise ConnectorError('connection store contains an invalid vault reference')
        if type(revoked_reason) is not str or len(revoked_reason) > 200:
            raise ConnectorError('connection store contains an invalid revocation reason')
        connected_at = self._validate_timestamp(raw.get('connected_at'), required=True)
        revoked_at = self._validate_timestamp(
            raw.get('revoked_at'), required=(status == 'revoked'))
        if status == 'revoked' and token_ref:
            raise ConnectorError('revoked connection still contains a vault reference')
        if status == 'connected' and (revoked_at or revoked_reason):
            raise ConnectorError('active connection contains revocation metadata')
        # Scan values only. Scanning under a field called token_ref would mark
        # even a harmless Vault locator as a credential field.
        if find_outbound_secrets(token_ref) or find_outbound_secrets(revoked_reason):
            raise ConnectorError('connection store contains credential-like data')
        return Connection(
            provider=provider,
            account=account,
            scopes=tuple(scopes),
            status=status,
            token_ref=token_ref,
            connected_at=connected_at,
            revoked_at=revoked_at,
            revoked_reason=revoked_reason,
        )

    def _read_store_locked(self) -> dict[tuple[str, str], Connection]:
        path = self._store_path
        if path is None or not path.exists():
            return {}
        if has_reparse_component(path) or not path.is_file():
            raise ConnectorError('connection store is not a safe regular file')
        try:
            size = path.stat().st_size
            if size > MAX_CONNECTION_STORE_BYTES:
                raise ConnectorError('connection store exceeds the size limit')
            document = json.loads(path.read_text(encoding='utf-8'))
        except ConnectorError:
            raise
        except (OSError, UnicodeError, json.JSONDecodeError, RecursionError, ValueError):
            raise ConnectorError('connection store is unreadable or corrupt; refusing to reset it') from None
        if (type(document) is not dict
                or set(document) != {'schema_version', 'connections'}
                or type(document.get('schema_version')) is not int
                or document.get('schema_version') != self._STORE_SCHEMA_VERSION
                or type(document.get('connections')) is not list):
            raise ConnectorError('connection store schema is unsupported or invalid')
        raw_rows = document['connections']
        if len(raw_rows) > MAX_CONNECTIONS:
            raise ConnectorError('connection store contains too many accounts')
        decoded: dict[tuple[str, str], Connection] = {}
        for raw in raw_rows:
            connection = self._decode_connection(raw)
            key = (connection.provider, connection.account)
            if key in decoded:
                raise ConnectorError('connection store contains duplicate accounts')
            decoded[key] = connection
        return decoded

    def _write_store_locked(self, rows: dict[tuple[str, str], Connection]) -> None:
        path = self._store_path
        if path is None:
            return
        if len(rows) > MAX_CONNECTIONS:
            raise ConnectorError(f'connection limit reached (max {MAX_CONNECTIONS})')
        document = {
            'schema_version': self._STORE_SCHEMA_VERSION,
            'connections': [
                connection.to_dict()
                for _, connection in sorted(rows.items(), key=lambda item: item[0])
            ],
        }
        try:
            encoded = json.dumps(
                document, ensure_ascii=False, allow_nan=False, separators=(',', ':')
            ).encode('utf-8')
        except (TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
            raise ConnectorError('connection metadata is not valid JSON') from None
        if len(encoded) > MAX_CONNECTION_STORE_BYTES:
            raise ConnectorError('connection store exceeds the size limit')

        temporary: Path | None = None
        try:
            with path_lock(path):
                if has_reparse_component(path.parent) or has_reparse_component(path):
                    raise ConnectorError('connection store path changed to a redirected path')
                fd, temporary_name = tempfile.mkstemp(
                    prefix=f'.{path.name}.', suffix='.tmp', dir=str(path.parent)
                )
                temporary = Path(temporary_name)
                if os.name == 'posix':
                    os.fchmod(fd, 0o600)
                with os.fdopen(fd, 'wb') as stream:
                    stream.write(encoded)
                    stream.flush()
                    os.fsync(stream.fileno())
                if has_reparse_component(temporary) or has_reparse_component(path):
                    raise ConnectorError('connection store destination changed during write')
                os.replace(temporary, path)
                temporary = None
                if os.name == 'posix':
                    try:
                        directory_fd = os.open(
                            path.parent, os.O_RDONLY | getattr(os, 'O_DIRECTORY', 0)
                        )
                        try:
                            os.fsync(directory_fd)
                        finally:
                            os.close(directory_fd)
                    except OSError:
                        pass
        except ConnectorError:
            if temporary is not None:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass
            raise
        except OSError:
            if temporary is not None:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass
            raise ConnectorError('connection store could not be written safely') from None

    def _refresh_locked(self) -> None:
        if self._store_path is None:
            return
        try:
            with path_lock(self._store_path):
                self._connections = self._read_store_locked()
        except ConnectorError:
            raise
        except (OSError, RuntimeError, ValueError):
            raise ConnectorError('connection store could not be refreshed safely') from None

    def refresh(self) -> int:
        """أعد تحميل الحالة من القرص (مفيد عند تشغيل أكثر من عملية VEIO)."""
        with self._lock:
            self._refresh_locked()
            return len(self._connections)

    def _mutate(self, operation: Callable[[dict[tuple[str, str], Connection]], Any]) -> Any:
        with self._lock:
            if self._store_path is None:
                candidate = self._copy_connections(self._connections)
                result = operation(candidate)
                self._connections = candidate
                return result
            try:
                with path_lock(self._store_path):
                    current = self._read_store_locked()
                    candidate = self._copy_connections(current)
                    result = operation(candidate)
                    if candidate != current:
                        self._write_store_locked(candidate)
                    self._connections = candidate
                    return result
            except ConnectorError:
                raise
            except (OSError, RuntimeError, ValueError):
                raise ConnectorError('connection metadata could not be updated safely') from None

    @staticmethod
    def _normalize_scopes(scopes: object) -> tuple[str, ...]:
        if scopes is None:
            return ()
        if isinstance(scopes, str) or not isinstance(scopes, (tuple, list, set, frozenset)):
            raise ConnectorError('scopes must be a list, tuple, or set of strings')
        if len(scopes) > MAX_CONNECTION_SCOPES:
            raise ConnectorError('too many scopes')
        result: list[str] = []
        for scope in scopes:
            if type(scope) is not str or not scope.strip() or len(scope.strip()) > 100:
                raise ConnectorError('each scope must contain 1-100 characters')
            normalized = scope.strip()
            if _SCOPE_FORMAT.fullmatch(normalized) is None:
                raise ConnectorError('scope format is invalid: no whitespace or control characters')
            if normalized not in result:
                result.append(normalized)
        return tuple(result)

    @staticmethod
    def _validate_token_ref(token_ref: object) -> str:
        if type(token_ref) is not str or len(token_ref) > 200:
            raise ConnectorError('token_ref must be a string of at most 200 characters')
        if token_ref and find_outbound_secrets(token_ref):
            raise ConnectorError('token_ref must reference the VEIO vault, not contain a raw credential')
        return token_ref

    def connect(self, *, provider: str, account: str, scopes: tuple = (),
                token_ref: str = '') -> dict:
        key = self._key(provider, account)
        normalized_scopes = self._normalize_scopes(scopes)
        safe_token_ref = self._validate_token_ref(token_ref)
        connection = Connection(
            provider=key[0],
            account=key[1],
            scopes=normalized_scopes,
            status='connected',
            token_ref=safe_token_ref,
            connected_at=self._utc_now(),
        )

        def add(rows: dict[tuple[str, str], Connection]) -> dict:
            rows[key] = connection
            if len(rows) > MAX_CONNECTIONS:
                raise ConnectorError(f'connection limit reached (max {MAX_CONNECTIONS})')
            return connection.to_dict()

        return self._mutate(add)

    def get(self, provider: str, account: str) -> dict | None:
        key = self._key(provider, account)
        with self._lock:
            self._refresh_locked()
            connection = self._connections.get(key)
            if connection is None or connection.status != 'connected':
                return None
            return connection.to_dict()

    def revoke(self, provider: str, account: str, reason: str = '') -> bool:
        key = self._key(provider, account)
        safe_reason = scrub_text(str(reason or 'user requested'), max_chars=200)

        def revoke_connection(rows: dict[tuple[str, str], Connection]) -> bool:
            connection = rows.get(key)
            if connection is None or connection.status != 'connected':
                return False
            connection.status = 'revoked'
            connection.revoked_at = self._utc_now()
            connection.revoked_reason = safe_reason
            connection.token_ref = ''
            return True

        return self._mutate(revoke_connection)

    def restore_revoked(
        self,
        *,
        provider: str,
        account: str,
        scopes: tuple = (),
        reason: str = 'restored from metadata backup',
    ) -> bool:
        """Atomically restore a metadata-only record in revoked state.

        This intentionally does not accept token_ref or timestamps from the
        backup. Imported accounts must authenticate again before use.
        """
        key = self._key(provider, account)
        normalized_scopes = self._normalize_scopes(scopes)
        safe_reason = scrub_text(str(reason or 'restored from metadata backup'), max_chars=200)
        now = self._utc_now()
        restored = Connection(
            provider=key[0],
            account=key[1],
            scopes=normalized_scopes,
            status='revoked',
            token_ref='',
            connected_at=now,
            revoked_at=now,
            revoked_reason=safe_reason,
        )

        def add_revoked(rows: dict[tuple[str, str], Connection]) -> bool:
            if key in rows:
                return False
            rows[key] = restored
            if len(rows) > MAX_CONNECTIONS:
                raise ConnectorError(f'connection limit reached (max {MAX_CONNECTIONS})')
            return True

        return bool(self._mutate(add_revoked))

    def list(self, provider: str = '') -> list[dict]:
        with self._lock:
            self._refresh_locked()
            rows = [
                connection.to_dict()
                for connection in self._connections.values()
                if not provider or connection.provider == str(provider).strip().lower()
            ]
        rows.sort(key=lambda row: (row['provider'], row['account']))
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

    def __init__(self, authorize: Callable[[str, str], None] | None = None,
                 *, connection_store_path: str | Path | None = None):
        self.catalog = AppCatalog()
        self.actions = ActionRegistry()
        self.triggers = TriggerRegistry()
        self.connections = ConnectionManager(store_path=connection_store_path)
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
