# -*- coding: utf-8 -*-
"""عميل MCP عبر stdio — باب واحد لأدوات خارجية بمعيار Model Context Protocol.

التصميم:
- JSON-RPC 2.0 أسطر جديدة (ndjson) على stdin/stdout لعملية خادم MCP.
- تشغيل الخادم واستدعاء الأدوات كلاهما يمر عبر البوابة المركزية (luna_gate).
- صلاحية لكل أداة: سياسة override لكل اسم أداة فوق الافتراضي app_control،
  مع سجل استخدام JSONL دائم يسجل كل محاولة (منحة/رفض) بلا أي محتوى وسائط.
- لا shell: الأمر قائمة صريحة، ولا يجوز تمرير نص دردشة كأمر.
- لا اكتشاف تلقائي ولا تسجيل خوادم من الإنترنت؛ الإعداد يدوي فقط.
- client بسيط متزامن مع مهلة زمنية؛ حقن transport للاختبار بدون عمليات حقيقية.
"""
from __future__ import annotations

import hashlib
import json
import os
import queue
import subprocess
import threading
import time
from pathlib import Path

from modules.foundation.secrets import scrub_text
from modules.foundation.outbound_guard import find_outbound_secrets
from modules.foundation.path_safety import has_reparse_component, path_lock

import luna_gate

PROTOCOL_VERSION = '2024-11-05'
CLIENT_INFO = {'name': 'veio-mcp-client', 'version': '0.1.0'}
DEFAULT_TOOL_PERMISSION = 'app_control'
MAX_USAGE_LOG_BYTES = 2 * 1024 * 1024
MAX_ERROR_CHARS = 200
MAX_TOOL_ARGUMENT_BYTES = 128_000


class McpError(RuntimeError):
    """خطأ في بروتوكول MCP أو في الخادم."""


class McpUsageLog:
    """سجل استخدام MCP: JSONL دائم للإلحاق فقط — أسماء وقرارات، بلا وسائط."""

    def __init__(self, path: str | Path | None = None, *, max_bytes: int = MAX_USAGE_LOG_BYTES):
        raw = path or os.environ.get('LUNA_MCP_USAGE_LOG') or (
            Path(__file__).resolve().parents[2] / 'lok_data' / 'mcp_usage.jsonl'
        )
        self.path = Path(raw).expanduser()
        self.max_bytes = max(64 * 1024, int(max_bytes))
        self._lock = path_lock(self.path)

    def record(self, server: str, tool: str, permission: str, decision: str, error: str = '') -> None:
        """يضيف سطرًا واحدًا: وقت، خادم، أداة، صلاحية، قرار، ووصف خطأ مقتطع."""
        entry = {
            'ts': time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime()),
            'server': str(server or '')[:120],
            'tool': str(tool or '')[:120],
            'permission': str(permission or '')[:60],
            'decision': 'granted' if decision == 'granted' else 'denied' if decision == 'denied' else 'error',
            'error': scrub_text(str(error or ''), replacement='[REDACTED]', max_chars=MAX_ERROR_CHARS),
        }
        line = json.dumps(entry, ensure_ascii=False) + '\n'
        with self._lock:
            try:
                if has_reparse_component(self.path):
                    return
                self.path.parent.mkdir(parents=True, exist_ok=True)
                if has_reparse_component(self.path):
                    return
                if self.path.exists() and self.path.stat().st_size > self.max_bytes:
                    rotated = self.path.with_name(self.path.stem + '.1' + self.path.suffix)
                    try:
                        os.replace(self.path, rotated)
                    except OSError:
                        # إن تعذر التدوير نُفرغ الملف الحالي بدل الفشل الصامت للأدوات.
                        try:
                            self.path.write_text('', encoding='utf-8')
                        except OSError:
                            return
                with open(self.path, 'a', encoding='utf-8') as stream:
                    stream.write(line)
            except OSError:
                # السجل تشخيصي: لا يجوز أن يكسر استدعاء الأداة نفسها.
                return

    def read(self, limit: int = 200, *, server: str | None = None, tool: str | None = None) -> list[dict]:
        """يقرأ أحدث الإدخالات (الأحدث أولًا) مع فلاتر اختيارية — للتدقيق."""
        limit = max(1, min(1000, int(limit)))
        server = (str(server).strip() if server else '') or None
        tool = (str(tool).strip() if tool else '') or None
        with self._lock:
            try:
                if has_reparse_component(self.path):
                    return []
                lines = self.path.read_text(encoding='utf-8', errors='replace').splitlines()
            except OSError:
                return []
        rows: list[dict] = []
        for line in reversed(lines):
            if len(rows) >= limit:
                break
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if not isinstance(entry, dict):
                continue
            if server and entry.get('server') != server:
                continue
            if tool and entry.get('tool') != tool:
                continue
            rows.append(entry)
        return rows


def read_usage_log(path: str | Path, limit: int = 200, *, server: str | None = None,
                   tool: str | None = None) -> list[dict]:
    """واجهة تدقيق مستقلة: قراءة أي سجل استخدام MCP من مساره."""
    return McpUsageLog(path).read(limit=limit, server=server, tool=tool)


class StdioMcpTransport:
    """نقل ndjson عبر عملية خادم MCP محلية — بلا shell وبلا توريد نص خام."""

    def __init__(self, command: list[str], cwd: str | None = None, env_extra: dict | None = None):
        if not isinstance(command, (list, tuple)) or not command or not all(isinstance(c, str) and c.strip() for c in command):
            raise ValueError('أمر خادم MCP يجب أن يكون قائمة نصوص صريحة.')
        self._command = [str(c) for c in command]
        self._cwd = cwd
        self._env_extra = dict(env_extra or {})
        self._proc: subprocess.Popen | None = None
        self._reader: threading.Thread | None = None
        self._queue: queue.Queue = queue.Queue()

    def connect(self) -> None:
        if self._proc is not None:
            return
        env = dict(os.environ)
        env.update(self._env_extra)
        try:
            self._proc = subprocess.Popen(
                self._command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, text=True, encoding='utf-8',
                bufsize=1, cwd=self._cwd, env=env,
            )
        except OSError as exc:
            raise McpError(f'تعذر تشغيل خادم MCP: {type(exc).__name__}') from exc
        self._reader = threading.Thread(target=self._read_loop, daemon=True)
        self._reader.start()

    def _read_loop(self) -> None:
        proc = self._proc
        if proc is None or proc.stdout is None:
            return
        for line in proc.stdout:
            line = line.strip()
            if not line:
                continue
            self._queue.put(line)
        self._queue.put(None)

    def send(self, message: dict) -> None:
        proc = self._proc
        if proc is None or proc.stdin is None:
            raise McpError('النقل غير متصل.')
        try:
            proc.stdin.write(json.dumps(message, ensure_ascii=False) + '\n')
            proc.stdin.flush()
        except (OSError, ValueError) as exc:
            raise McpError(f'فشل الإرسال إلى خادم MCP: {type(exc).__name__}') from exc

    def recv(self, timeout: float) -> dict | None:
        try:
            line = self._queue.get(timeout=timeout)
        except queue.Empty:
            raise McpError('انتهت مهلة انتظار رد خادم MCP.') from None
        if line is None:
            raise McpError('أغلق خادم MCP القناة.')
        try:
            message = json.loads(line)
        except ValueError as exc:
            raise McpError('رسالة MCP غير صالحة (JSON).') from exc
        if not isinstance(message, dict):
            raise McpError('رسالة MCP يجب أن تكون كائن JSON.')
        return message

    def close(self) -> None:
        proc = self._proc
        self._proc = None
        if proc is None:
            return
        try:
            if proc.stdin:
                proc.stdin.close()
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
        except OSError:
            pass


class McpClient:
    """عميل متزامن لخادم MCP واحد — صلاحية لكل أداة وسجل استخدام لكل محاولة."""

    def __init__(self, server_name: str, command: list[str], transport=None,
                 timeout: float = 15.0, cwd: str | None = None, env_extra: dict | None = None,
                 usage_log: McpUsageLog | None = None,
                 tool_permissions: dict[str, str] | None = None):
        self.server_name = str(server_name or '').strip()
        if not self.server_name:
            raise ValueError('اسم خادم MCP مطلوب.')
        self._timeout = max(1.0, float(timeout))
        self._transport = transport if transport is not None else StdioMcpTransport(command, cwd=cwd, env_extra=env_extra)
        self._next_id = 1
        self._lock = threading.RLock()
        self._server_info: dict | None = None
        self._initialized = False
        # تدقيق المرحلة 14: سجل استخدام اختياري (None = معطل) وسياسة صلاحيات لكل أداة.
        self.usage_log = usage_log
        self._tool_permissions: dict[str, str] = {}
        for name, permission in dict(tool_permissions or {}).items():
            key = str(name).strip()
            value = str(permission).strip()
            if not key or not value:
                raise ValueError('سياسة صلاحيات MCP: اسم الأداة والصلاحية نصوص غير فارغة.')
            self._tool_permissions[key] = value

    def permission_for_tool(self, tool: str) -> str:
        """الصلاحية المطلوبة لأداة بعينها — الافتراضي app_control ما لم توجد override."""
        key = str(tool or '').strip()
        return self._tool_permissions.get(key, DEFAULT_TOOL_PERMISSION)

    def audit_policy(self) -> dict:
        """لقطة تدقيق: الخادم، الافتراضي، وكل override معلن (قبل أي اتصال)."""
        return {
            'server': self.server_name,
            'default_permission': DEFAULT_TOOL_PERMISSION,
            'overrides': dict(sorted(self._tool_permissions.items())),
            'usage_log_enabled': self.usage_log is not None,
            'usage_log_path': str(self.usage_log.path) if self.usage_log else None,
        }

    def start(self) -> dict:
        """تشغيل الخادم وإتمام المصافحة — يتطلب موافقة app_control حية."""
        try:
            luna_gate.require('app_control', f'mcp start: {self.server_name}', origin='agent')
        except Exception as exc:
            self._record('(server_start)', 'app_control', 'denied', exc)
            raise
        self._record('(server_start)', 'app_control', 'granted')
        with self._lock:
            self._transport.connect()
            result = self._request('initialize', {
                'protocolVersion': PROTOCOL_VERSION,
                'capabilities': {},
                'clientInfo': CLIENT_INFO,
            })
            if isinstance(result, dict):
                self._server_info = result.get('serverInfo') if isinstance(result.get('serverInfo'), dict) else None
            self._notify('notifications/initialized')
            self._initialized = True
            return result if isinstance(result, dict) else {}

    def list_tools(self) -> list[dict]:
        self._ensure_initialized()
        result = self._request('tools/list', {})
        tools = result.get('tools') if isinstance(result, dict) else None
        return [t for t in (tools or []) if isinstance(t, dict)]

    def call_tool(self, tool: str, arguments: dict | None = None) -> dict:
        """استدعاء مباشر: يفرض موافقة البوابة المركزية لكل أداة."""
        return self._call_tool(tool, arguments, require_gate=True)

    def _call_tool_after_hub_authorization(
        self, tool: str, arguments: dict | None = None
    ) -> dict:
        """مسار داخلي لمركز VEIO بعد نجاح بوابته بالفعل.

        يمنع استهلاك موافقة one-shot مرتين عند تغليف هذا العميل داخل
        McpConnectorProvider؛ يظل فحص الوسائط والتطبيع والسجل كما هي.
        لا تستدعِه إلا من VeioIntegrationHub بعد authorize ناجح.
        """
        return self._call_tool(tool, arguments, require_gate=False)

    def _call_tool(
        self, tool: str, arguments: dict | None = None, *, require_gate: bool
    ) -> dict:
        """المسار المشترك لاستدعاء أداة MCP مع تحقق payload موحد."""
        self._ensure_initialized()
        tool = str(tool or '').strip()
        if not tool:
            raise ValueError('اسم الأداة مطلوب.')
        permission = self.permission_for_tool(tool)
        # Reject credentials before the approval prompt and before tools/call.
        findings = find_outbound_secrets(arguments if arguments is not None else {})
        if findings:
            error = McpError(
                'outbound MCP arguments blocked by credential guard: '
                + ', '.join(findings)
            )
            self._record(tool, permission, 'denied', error)
            raise error
        if arguments is not None and not isinstance(arguments, dict):
            error = McpError('MCP tool arguments must be a JSON object.')
            self._record(tool, permission, 'denied', error)
            raise error
        # Canonicalize arguments once, then bind approval to the exact payload digest.
        # The digest avoids exposing personal data in approval prompts and audit records.
        try:
            encoded_arguments = json.dumps(
                arguments if arguments is not None else {},
                ensure_ascii=False,
                sort_keys=True,
                separators=(',', ':'),
                allow_nan=False,
            ).encode('utf-8')
        except (TypeError, ValueError, UnicodeError):
            error = McpError('MCP tool arguments must be finite, serializable JSON.')
            self._record(tool, permission, 'denied', error)
            raise error from None
        if len(encoded_arguments) > MAX_TOOL_ARGUMENT_BYTES:
            error = McpError('MCP tool arguments exceed the 128 KiB safety limit.')
            self._record(tool, permission, 'denied', error)
            raise error
        canonical_arguments = json.loads(encoded_arguments.decode('utf-8'))
        payload_digest = hashlib.sha256(encoded_arguments).hexdigest()
        action_description = (
            f'mcp tool {self.server_name}.{tool} arguments_sha256={payload_digest}'
        )
        if require_gate:
            try:
                luna_gate.require(permission, action_description, origin='agent')
            except Exception as exc:
                self._record(tool, permission, 'denied', exc)
                raise
        try:
            result = self._request(
                'tools/call', {'name': tool, 'arguments': canonical_arguments}
            )
        except Exception as exc:
            self._record(tool, permission, 'error', exc)
            raise
        self._record(tool, permission, 'granted')
        return result if isinstance(result, dict) else {}

    def close(self) -> None:
        with self._lock:
            try:
                self._transport.close()
            except Exception:
                pass
            self._initialized = False

    def _record(self, tool: str, permission: str, decision: str, error: Exception | str = '') -> None:
        log = self.usage_log
        if log is None:
            return
        message = error if isinstance(error, str) else f'{type(error).__name__}: {error}'
        try:
            log.record(self.server_name, tool, permission, decision, message)
        except Exception:
            # السجل تشخيصي ولا يكسر مسار الأداة أبدًا.
            return

    def _ensure_initialized(self) -> None:
        if not self._initialized:
            raise McpError('العميل غير مهيأ — استدعِ start() أولًا.')

    def _notify(self, method: str, params: dict | None = None) -> None:
        message = {'jsonrpc': '2.0', 'method': method}
        if params is not None:
            message['params'] = params
        self._transport.send(message)

    def _request(self, method: str, params: dict) -> dict:
        with self._lock:
            request_id = self._next_id
            self._next_id += 1
        self._transport.send({'jsonrpc': '2.0', 'id': request_id, 'method': method, 'params': params})
        guard = 0
        while True:
            guard += 1
            if guard > 100:
                raise McpError('تجاوز حد رسائل MCP بدون رد مطابق.')
            message = self._transport.recv(timeout=self._timeout)
            if message.get('id') != request_id:
                continue
            if 'error' in message:
                err = message.get('error') or {}
                err_text = err.get('message', err) if isinstance(err, dict) else err
                raise McpError(f"خطأ MCP من الخادم: {scrub_text(str(err_text), replacement='[REDACTED]', max_chars=200)}")
            result = message.get('result')
            if not isinstance(result, dict):
                return {}
            # بعض بوابات النقل تلفّ خطأ الخادم داخل result بدل المستوى الأعلى.
            nested_error = result.get('error')
            if nested_error:
                nested_text = nested_error.get('message', nested_error) if isinstance(nested_error, dict) else nested_error
                raise McpError(f"خطأ MCP من الخادم: {scrub_text(str(nested_text), replacement='[REDACTED]', max_chars=200)}")
            return result
