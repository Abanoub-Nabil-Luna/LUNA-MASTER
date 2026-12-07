# -*- coding: utf-8 -*-
"""عميل MCP عبر stdio — باب واحد لأدوات خارجية بمعيار Model Context Protocol.

التصميم:
- JSON-RPC 2.0 أسطر جديدة (ndjson) على stdin/stdout لعملية خادم MCP.
- تشغيل الخادم واستدعاء الأدوات كلاهما يمر عبر البوابة المركزية (luna_gate).
- لا shell: الأمر قائمة صريحة، ولا يجوز تمرير نص دردشة كأمر.
- لا اكتشاف تلقائي ولا تسجيل خوادم من الإنترنت؛ الإعداد يدوي فقط.
- client بسيط متزامن مع مهلة زمنية؛ حقن transport للاختبار بدون عمليات حقيقية.
"""
from __future__ import annotations

import json
import os
import queue
import subprocess
import threading

import luna_gate
from modules.foundation.permissions import PermissionDenied

PROTOCOL_VERSION = '2024-11-05'
CLIENT_INFO = {'name': 'veio-mcp-client', 'version': '0.1.0'}


class McpError(RuntimeError):
    """خطأ في بروتوكول MCP أو في الخادم."""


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
    """عميل متزامن لخادم MCP واحد — كل فعل حساس يمر عبر بوابة VEIO."""

    def __init__(self, server_name: str, command: list[str], transport=None,
                 timeout: float = 15.0, cwd: str | None = None, env_extra: dict | None = None):
        self.server_name = str(server_name or '').strip()
        if not self.server_name:
            raise ValueError('اسم خادم MCP مطلوب.')
        self._timeout = max(1.0, float(timeout))
        self._transport = transport if transport is not None else StdioMcpTransport(command, cwd=cwd, env_extra=env_extra)
        self._next_id = 1
        self._lock = threading.RLock()
        self._server_info: dict | None = None
        self._initialized = False

    def start(self) -> dict:
        """تشغيل الخادم وإتمام المصافحة — يتطلب موافقة app_control حية."""
        luna_gate.require('app_control', f'mcp start: {self.server_name}', origin='agent')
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
        """استدعاء أداة واحدة — موافقة مركزية منفصلة لكل استدعاء."""
        self._ensure_initialized()
        tool = str(tool or '').strip()
        if not tool:
            raise ValueError('اسم الأداة مطلوب.')
        luna_gate.require('app_control', f'mcp tool {self.server_name}.{tool}', origin='agent')
        result = self._request('tools/call', {'name': tool, 'arguments': dict(arguments or {})})
        return result if isinstance(result, dict) else {}

    def close(self) -> None:
        with self._lock:
            try:
                self._transport.close()
            except Exception:
                pass
            self._initialized = False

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
                raise McpError(f"خطأ MCP من الخادم: {str(err.get('message', err))[:200]}")
            result = message.get('result')
            return result if isinstance(result, dict) else {}
