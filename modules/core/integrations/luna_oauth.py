"""OAuth 2.1 support for VEIO's Streamable HTTP MCP connections.

The OAuth protocol implementation is delegated to the pinned official MCP Python SDK.
This module owns only VEIO-specific token persistence, the loopback browser callback,
and a synchronous adapter matching the existing IntegrationHub MCP client interface.
"""
from __future__ import annotations

import asyncio
import ctypes
import hashlib
import json
import os
import queue
import re
import tempfile
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

from modules.foundation.path_safety import has_reparse_component, path_lock
from modules.foundation.outbound_guard import find_outbound_secrets
from urllib.parse import parse_qs, urlparse

_DPAPI_MAGIC = b"VEIO-DPAPI-1:"
_PLAIN_MAGIC = b"VEIO-PLAIN-1:"
_DPAPI_ENTROPY = b"VEIO.MCP.OAUTH.v1"
_MAX_STORE_BYTES = 1024 * 1024
_MAX_TOOL_ARGUMENT_BYTES = 128 * 1024
_DEFAULT_CALLBACK_PORT = 8765


class OAuthMCPError(RuntimeError):
    """Safe, user-facing OAuth failure without token or authorization-code details."""


def _dpapi_encrypt(payload: bytes) -> bytes:
    if os.name != "nt":
        raise OAuthMCPError("تشفير DPAPI متاح على Windows فقط.")
    from ctypes import wintypes

    class DataBlob(ctypes.Structure):
        _fields_ = [
            ("cbData", wintypes.DWORD),
            ("pbData", ctypes.POINTER(ctypes.c_ubyte)),
        ]

    crypt32 = ctypes.WinDLL("Crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("Kernel32", use_last_error=True)
    crypt32.CryptProtectData.argtypes = [
        ctypes.POINTER(DataBlob), wintypes.LPCWSTR, ctypes.POINTER(DataBlob),
        wintypes.LPVOID, wintypes.LPVOID, wintypes.DWORD, ctypes.POINTER(DataBlob),
    ]
    crypt32.CryptProtectData.restype = wintypes.BOOL
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p

    source_buffer = ctypes.create_string_buffer(payload)
    entropy_buffer = ctypes.create_string_buffer(_DPAPI_ENTROPY)
    source = DataBlob(len(payload), ctypes.cast(source_buffer, ctypes.POINTER(ctypes.c_ubyte)))
    entropy = DataBlob(
        len(_DPAPI_ENTROPY), ctypes.cast(entropy_buffer, ctypes.POINTER(ctypes.c_ubyte))
    )
    destination = DataBlob()
    try:
        if not crypt32.CryptProtectData(
            ctypes.byref(source), "VEIO MCP OAuth credentials", ctypes.byref(entropy),
            None, None, 0x1, ctypes.byref(destination),
        ):
            raise OAuthMCPError("تعذر تشفير بيانات OAuth باستخدام Windows DPAPI.")
        return ctypes.string_at(destination.pbData, destination.cbData)
    finally:
        if source.cbData:
            ctypes.memset(source.pbData, 0, source.cbData)
        if destination.pbData:
            kernel32.LocalFree(ctypes.cast(destination.pbData, ctypes.c_void_p))


def _dpapi_decrypt(payload: bytes) -> bytes:
    if os.name != "nt":
        raise OAuthMCPError("ملف OAuth مشفر بـWindows DPAPI ولا يمكن فتحه على هذا النظام.")
    from ctypes import wintypes

    class DataBlob(ctypes.Structure):
        _fields_ = [
            ("cbData", wintypes.DWORD),
            ("pbData", ctypes.POINTER(ctypes.c_ubyte)),
        ]

    crypt32 = ctypes.WinDLL("Crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("Kernel32", use_last_error=True)
    crypt32.CryptUnprotectData.argtypes = [
        ctypes.POINTER(DataBlob), ctypes.POINTER(wintypes.LPWSTR),
        ctypes.POINTER(DataBlob), wintypes.LPVOID, wintypes.LPVOID,
        wintypes.DWORD, ctypes.POINTER(DataBlob),
    ]
    crypt32.CryptUnprotectData.restype = wintypes.BOOL
    kernel32.LocalFree.argtypes = [wintypes.HLOCAL]
    kernel32.LocalFree.restype = wintypes.HLOCAL

    source_buffer = ctypes.create_string_buffer(payload)
    entropy_buffer = ctypes.create_string_buffer(_DPAPI_ENTROPY)
    source = DataBlob(len(payload), ctypes.cast(source_buffer, ctypes.POINTER(ctypes.c_ubyte)))
    entropy = DataBlob(
        len(_DPAPI_ENTROPY), ctypes.cast(entropy_buffer, ctypes.POINTER(ctypes.c_ubyte))
    )
    destination = DataBlob()
    description = wintypes.LPWSTR()
    try:
        if not crypt32.CryptUnprotectData(
            ctypes.byref(source), ctypes.byref(description), ctypes.byref(entropy),
            None, None, 0x1, ctypes.byref(destination),
        ):
            raise OAuthMCPError("تعذر فك تشفير بيانات OAuth لحساب Windows الحالي.")
        return ctypes.string_at(destination.pbData, destination.cbData)
    finally:
        if destination.pbData and destination.cbData:
            ctypes.memset(destination.pbData, 0, destination.cbData)
        if source.cbData:
            ctypes.memset(source.pbData, 0, source.cbData)
        if destination.pbData:
            kernel32.LocalFree(ctypes.cast(destination.pbData, ctypes.c_void_p))
        if description:
            kernel32.LocalFree(ctypes.cast(description, ctypes.c_void_p))


def default_oauth_root(env=None) -> Path:
    source = os.environ if env is None else env
    if os.name == "nt":
        base = str(source.get("LOCALAPPDATA", "") or "").strip()
        root = Path(base) if base else Path.home() / "AppData" / "Local"
        return root / "VEIO" / "OAuth"
    base = str(source.get("XDG_CONFIG_HOME", "") or "").strip()
    root = Path(base) if base else Path.home() / ".config"
    return root / "veio" / "oauth"


class MCPTokenStorage:
    """MCP SDK TokenStorage implementation with Windows-current-user DPAPI.

    On non-Windows developer/test systems, the store uses mode 0600 as a fallback.
    Windows never falls back to plaintext if DPAPI is unavailable.
    """

    def __init__(
        self,
        server_name: str,
        server_url: str,
        *,
        env=None,
        root: str | Path | None = None,
        protector=None,
        unprotector=None,
    ) -> None:
        self.server_name = str(server_name or "").strip().lower()
        self.server_url = str(server_url or "").strip()
        if not re.fullmatch(r"[a-z][a-z0-9_]{1,39}", self.server_name):
            raise OAuthMCPError("اسم خادم OAuth غير صالح.")
        if not self.server_url.startswith("https://"):
            raise OAuthMCPError("مصادقة OAuth لخوادم MCP تتطلب HTTPS.")
        digest = hashlib.sha256(
            (self.server_name + "\n" + self.server_url).encode("utf-8")
        ).hexdigest()[:16]
        self.path = (Path(root).expanduser() if root is not None else default_oauth_root(env))
        self.path = self.path / f"{self.server_name}-{digest}.bin"
        self._lock = path_lock(self.path)
        self._protector = protector or _dpapi_encrypt
        self._unprotector = unprotector or _dpapi_decrypt

    def _encode(self, payload: bytes) -> bytes:
        if os.name == "nt":
            return _DPAPI_MAGIC + self._protector(payload)
        return _PLAIN_MAGIC + payload

    def _decode(self, payload: bytes) -> bytes:
        if payload.startswith(_DPAPI_MAGIC):
            return self._unprotector(payload[len(_DPAPI_MAGIC):])
        if payload.startswith(_PLAIN_MAGIC):
            if os.name == "nt":
                raise OAuthMCPError("تم رفض مخزن OAuth غير المشفر على Windows.")
            return payload[len(_PLAIN_MAGIC):]
        raise OAuthMCPError("صيغة مخزن OAuth غير معروفة؛ لم يتم تحميل أي رمز.")

    def _assert_path_safe(self) -> None:
        if has_reparse_component(self.path):
            raise OAuthMCPError("مسار مخزن OAuth يحتوي رابطًا رمزيًا أو نقطة إعادة توجيه.")

    def _read_document(self) -> dict[str, Any]:
        with self._lock:
            return self._read_document_unlocked()

    def _read_document_unlocked(self) -> dict[str, Any]:
        self._assert_path_safe()
        if not self.path.exists():
            return {"version": 1, "tokens": None, "client_info": None}
        try:
            if self.path.stat().st_size > _MAX_STORE_BYTES:
                raise OAuthMCPError("مخزن OAuth تجاوز حد الحجم.")
            raw = self._decode(self.path.read_bytes())
            data = json.loads(raw.decode("utf-8"))
        except OAuthMCPError:
            raise
        except Exception:
            raise OAuthMCPError("تعذر قراءة مخزن OAuth؛ أزل الجلسة وأعد ربط الخدمة.") from None
        if not isinstance(data, dict) or data.get("version") != 1:
            raise OAuthMCPError("إصدار مخزن OAuth غير مدعوم.")
        if data.get("server_name") != self.server_name or data.get("server_url") != self.server_url:
            raise OAuthMCPError("مخزن OAuth لا يطابق خادم MCP المحدد.")
        return data

    def _write_document(self, data: dict[str, Any]) -> None:
        with self._lock:
            self._write_document_unlocked(data)

    def _write_document_unlocked(self, data: dict[str, Any]) -> None:
        self._assert_path_safe()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._assert_path_safe()
        document = {
            "version": 1,
            "server_name": self.server_name,
            "server_url": self.server_url,
            "tokens": data.get("tokens"),
            "client_info": data.get("client_info"),
        }
        raw = json.dumps(document, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        if len(raw) > _MAX_STORE_BYTES:
            raise OAuthMCPError("بيانات OAuth تجاوزت حد الحجم.")
        encoded = self._encode(raw)
        try:
            os.chmod(self.path.parent, 0o700)
        except OSError:
            pass
        fd, temporary = tempfile.mkstemp(prefix=".veio-oauth-", suffix=".tmp", dir=str(self.path.parent))
        try:
            try:
                os.chmod(temporary, 0o600)
            except OSError:
                pass
            with os.fdopen(fd, "wb") as stream:
                stream.write(encoded)
                stream.flush()
                os.fsync(stream.fileno())
            self._assert_path_safe()
            os.replace(temporary, self.path)
            try:
                os.chmod(self.path, 0o600)
            except OSError:
                pass
        finally:
            try:
                os.unlink(temporary)
            except OSError:
                pass

    async def get_tokens(self):
        from mcp.shared.auth import OAuthToken

        raw = self._read_document().get("tokens")
        if not isinstance(raw, dict):
            return None
        try:
            return OAuthToken.model_validate(raw)
        except Exception:
            return None

    async def set_tokens(self, tokens) -> None:
        with self._lock:
            data = self._read_document()
            data["tokens"] = tokens.model_dump(mode="json", exclude_none=True)
            self._write_document(data)

    async def get_client_info(self):
        from mcp.shared.auth import OAuthClientInformationFull

        raw = self._read_document().get("client_info")
        if not isinstance(raw, dict):
            return None
        try:
            return OAuthClientInformationFull.model_validate(raw)
        except Exception:
            return None

    async def set_client_info(self, client_info) -> None:
        with self._lock:
            data = self._read_document()
            data["client_info"] = client_info.model_dump(mode="json", exclude_none=True)
            self._write_document(data)

    async def clear_tokens(self) -> None:
        with self._lock:
            data = self._read_document()
            data["tokens"] = None
            self._write_document(data)

    async def clear(self) -> None:
        with self._lock:
            self._assert_path_safe()
            try:
                self.path.unlink(missing_ok=True)
            except OSError:
                raise OAuthMCPError("تعذر إزالة جلسة OAuth من جهازك.") from None

    def has_saved_session(self) -> bool:
        try:
            data = self._read_document()
            return isinstance(data.get("tokens"), dict)
        except OAuthMCPError:
            return False


class _LoopbackCallback:
    """Short-lived one-use OAuth callback server bound only to 127.0.0.1."""

    def __init__(self, port: int = _DEFAULT_CALLBACK_PORT, timeout: int = 300) -> None:
        self.port = int(port)
        self.timeout = max(30, min(int(timeout), 600))
        self.redirect_uri = f"http://127.0.0.1:{self.port}/oauth/callback"
        self._result: queue.Queue[dict[str, str]] = queue.Queue(maxsize=1)
        self._server: HTTPServer | None = None
        self._thread: threading.Thread | None = None

    def _start(self) -> None:
        if self._server is not None:
            return
        result_queue = self._result

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                parsed = urlparse(self.path)
                if parsed.path != "/oauth/callback":
                    self.send_error(404)
                    return
                values = parse_qs(parsed.query, keep_blank_values=True)
                result = {
                    key: str(values.get(key, [""])[0])
                    for key in ("code", "state", "iss", "error", "error_description")
                }
                try:
                    result_queue.put_nowait(result)
                except queue.Full:
                    self.send_error(409)
                    return
                body = (
                    "<!doctype html><html><meta charset='utf-8'><title>VEIO</title>"
                    "<body><h2>تم استلام رد تسجيل الدخول.</h2>"
                    "<p>ارجع إلى VEIO لإكمال ربط الخدمة. يمكنك إغلاق هذه النافذة.</p>"
                    "</body></html>"
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, _format, *_args):
                return

        try:
            self._server = HTTPServer(("127.0.0.1", self.port), Handler)
            self.port = int(self._server.server_address[1])
            self.redirect_uri = f"http://127.0.0.1:{self.port}/oauth/callback"
        except OSError:
            raise OAuthMCPError(
                f"تعذر فتح منفذ رجوع OAuth المحلي {self.port}. أغلق التطبيق الذي يستخدمه ثم أعد المحاولة."
            ) from None
        self._server.timeout = 1
        self._thread = threading.Thread(
            target=self._server.serve_forever, kwargs={"poll_interval": 0.2},
            name="VEIO-OAuth-Callback", daemon=True,
        )
        self._thread.start()

    async def redirect(self, authorization_url: str) -> None:
        parsed = urlparse(str(authorization_url or ""))
        if parsed.scheme != "https" or not parsed.hostname:
            raise OAuthMCPError("رفض VEIO فتح عنوان تسجيل دخول غير آمن.")
        self._start()
        try:
            opened = webbrowser.open(authorization_url, new=1, autoraise=True)
        except Exception:
            opened = False
        if not opened:
            self.close()
            raise OAuthMCPError("تعذر فتح متصفح تسجيل الدخول الافتراضي.")

    def _wait(self) -> dict[str, str]:
        try:
            return self._result.get(timeout=self.timeout)
        except queue.Empty:
            raise OAuthMCPError("انتهت مهلة تسجيل الدخول؛ لم يصل رد المتصفح.") from None

    async def callback(self):
        from mcp.shared.auth import AuthorizationCodeResult

        try:
            result = await asyncio.to_thread(self._wait)
            if result.get("error"):
                error = result["error"][:80]
                raise OAuthMCPError(f"رفض مزود OAuth تسجيل الدخول ({error}).")
            if not result.get("code") or not result.get("state"):
                raise OAuthMCPError("رد OAuth لا يحتوي رمز التفويض وحالة التحقق المطلوبة.")
            return AuthorizationCodeResult(
                code=result["code"],
                state=result["state"],
                iss=result.get("iss") or None,
            )
        finally:
            self.close()

    def close(self) -> None:
        server, self._server = self._server, None
        if server is not None:
            try:
                server.shutdown()
                server.server_close()
            except Exception:
                pass
        thread, self._thread = self._thread, None
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=1)


class OAuthMCPClient:
    """Synchronous VEIO adapter over the official MCP SDK's OAuth-capable transport."""

    def __init__(
        self,
        server_name: str,
        server_url: str,
        *,
        env=None,
        scope: str = "",
        client_id_env: str = "",
        client_secret_env: str = "",
        token_endpoint_auth_method: str = "none",
        authorize=None,
        usage_log=None,
        callback_port: int | None = None,
        storage_root: str | Path | None = None,
    ) -> None:
        self.server_name = str(server_name)
        self.server_url = str(server_url)
        self.env = os.environ if env is None else env
        self.scope = str(scope or "").strip()
        self.client_id_env = str(client_id_env or "").strip()
        self.client_secret_env = str(client_secret_env or "").strip()
        self.token_endpoint_auth_method = str(token_endpoint_auth_method or "none").strip()
        self.authorize = authorize
        self.usage_log = usage_log
        raw_port = callback_port if callback_port is not None else self.env.get(
            "VEIO_OAUTH_REDIRECT_PORT", _DEFAULT_CALLBACK_PORT
        )
        try:
            self.callback_port = int(raw_port)
        except (TypeError, ValueError):
            raise OAuthMCPError("منفذ رجوع OAuth غير صالح.") from None
        # المنفذ 0 = اختيار منفذ متاح تلقائيًا من نظام التشغيل عند بدء المستمع.
        if self.callback_port != 0 and not 1024 <= self.callback_port <= 65535:
            raise OAuthMCPError("منفذ رجوع OAuth يجب أن يكون بين 1024 و65535.")
        if self.token_endpoint_auth_method not in {
            "none", "client_secret_post", "client_secret_basic"
        }:
            raise OAuthMCPError("طريقة مصادقة OAuth عند Token Endpoint غير مدعومة.")
        self.storage = MCPTokenStorage(
            self.server_name, self.server_url, env=self.env, root=storage_root
        )

    def _require_approval(self, operation: str) -> None:
        if not callable(self.authorize):
            raise OAuthMCPError("تم رفض اتصال OAuth: لا توجد موافقة شبكة مركزية.")
        self.authorize(operation)

    def _record_usage(self, operation: str, decision: str, error: Exception | None = None) -> None:
        if self.usage_log is None:
            return
        try:
            self.usage_log.record(
                self.server_name,
                operation,
                "network",
                decision,
                type(error).__name__ if error is not None else "",
            )
        except Exception:
            return

    def _run_audited_operation(
        self, operation: str, callback, *, audit_operation: str | None = None
    ):
        # Keep payload digests in authorization descriptions, but keep the
        # usage log at tool-name granularity (never arguments or result bodies).
        audit_name = audit_operation or operation
        try:
            self._require_approval(operation)
        except Exception as exc:
            self._record_usage(audit_name, "denied", exc)
            raise
        try:
            result = callback()
        except Exception as exc:
            self._record_usage(audit_name, "error", exc)
            raise
        self._record_usage(audit_name, "granted")
        return result

    async def _prepare_provider(self):
        import httpx2
        from pydantic import AnyUrl
        from mcp.client.auth import OAuthClientProvider
        from mcp.shared.auth import OAuthClientInformationFull, OAuthClientMetadata

        # Validate configured credentials before opening the loopback listener.
        client_id = str(self.env.get(self.client_id_env, "") or "").strip() if self.client_id_env else ""
        client_secret = (
            str(self.env.get(self.client_secret_env, "") or "").strip()
            if self.client_secret_env else ""
        )
        if self.client_id_env and not client_id:
            raise OAuthMCPError(
                f"متغير OAuth Client ID غير مضبوط: {self.client_id_env}. لا تضع قيمته في integrations.json."
            )
        if self.client_secret_env and not client_secret:
            raise OAuthMCPError(
                f"متغير سر OAuth غير مضبوط: {self.client_secret_env}. لا تضع قيمته في integrations.json."
            )
        if client_secret and not client_id:
            raise OAuthMCPError("ضبط OAuth client secret يتطلب أيضًا متغير OAuth client ID.")
        if client_id:
            if self.token_endpoint_auth_method in {"client_secret_basic", "client_secret_post"} and not client_secret:
                raise OAuthMCPError("مزود OAuth يتطلب Client Secret؛ اضبط متغيره قبل تسجيل الدخول.")
            if self.token_endpoint_auth_method == "none" and client_secret:
                raise OAuthMCPError("لا يمكن استخدام Client Secret مع token endpoint auth method=none.")

        callback = _LoopbackCallback(self.callback_port)
        try:
            callback._start()
            redirect_uri = AnyUrl(callback.redirect_uri)
            metadata = OAuthClientMetadata(
                client_name="VEIO",
                redirect_uris=[redirect_uri],
                grant_types=["authorization_code", "refresh_token"],
                response_types=["code"],
                scope=self.scope or None,
                token_endpoint_auth_method=self.token_endpoint_auth_method,
            )

            if client_id:
                info = OAuthClientInformationFull(
                    client_id=client_id,
                    client_secret=client_secret or None,
                    redirect_uris=[redirect_uri],
                    response_types=["code"],
                    grant_types=["authorization_code", "refresh_token"],
                    client_name="VEIO",
                    scope=self.scope or None,
                    token_endpoint_auth_method=self.token_endpoint_auth_method,
                    application_type="native",
                )
                await self.storage.set_client_info(info)

            provider = OAuthClientProvider(
                server_url=self.server_url,
                client_metadata=metadata,
                storage=self.storage,
                redirect_handler=callback.redirect,
                callback_handler=callback.callback,
            )
            return httpx2, provider, callback
        except Exception:
            callback.close()
            raise

    async def _perform(self, operation: str, tool_name: str = "", arguments: dict | None = None):
        from mcp import Client
        from mcp.client.streamable_http import streamable_http_client

        httpx2, provider, callback = await self._prepare_provider()
        try:
            timeout = httpx2.Timeout(30.0, read=300.0)
            async with httpx2.AsyncClient(auth=provider, timeout=timeout) as http_client:
                transport = streamable_http_client(self.server_url, http_client=http_client)
                async with Client(transport) as client:
                    if operation == "tools/list":
                        result = await client.list_tools()
                        return [
                            item.model_dump(mode="json", by_alias=True)
                            for item in (getattr(result, "tools", []) or [])
                        ]
                    result = await client.call_tool(tool_name, arguments or {})
                    if getattr(result, "isError", False):
                        content = getattr(result, "content", []) or []
                        detail = " ".join(
                            str(getattr(item, "text", ""))
                            for item in content if getattr(item, "text", None)
                        )
                        raise OAuthMCPError("أداة MCP أعادت خطأ: " + detail[:300])
                    content = getattr(result, "content", []) or []
                    parts = [
                        str(getattr(item, "text", ""))
                        for item in content if getattr(item, "text", None)
                    ]
                    if parts:
                        return "\n".join(parts)[:200_000]
                    if getattr(result, "structuredContent", None) is not None:
                        return json.dumps(result.structuredContent, ensure_ascii=False)[:200_000]
                    return json.dumps(
                        result.model_dump(mode="json", by_alias=True), ensure_ascii=False
                    )[:200_000]
        finally:
            callback.close()

    @staticmethod
    def _run_sync(coroutine_factory):
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(coroutine_factory())

        result: list[Any] = []
        failure: list[BaseException] = []

        def run_in_thread():
            try:
                result.append(asyncio.run(coroutine_factory()))
            except BaseException as exc:
                failure.append(exc)

        thread = threading.Thread(target=run_in_thread, name="VEIO-MCP-OAuth", daemon=True)
        thread.start()
        thread.join()
        if failure:
            raise failure[0]
        return result[0] if result else None

    def list_tools(self) -> list[dict[str, Any]]:
        def operation():
            try:
                return self._run_sync(lambda: self._perform("tools/list"))
            except OAuthMCPError:
                raise
            except Exception as exc:
                raise OAuthMCPError(
                    f"تعذر إكمال اتصال MCP عبر OAuth ({type(exc).__name__}). راجع إعداد OAuth وموافقة مساحة العمل."
                ) from None
        return self._run_audited_operation("tools/list", operation)

    def call_tool(self, name: str, arguments: dict | None = None) -> str:
        tool_name = str(name or "").strip()
        if not tool_name or len(tool_name) > 254 or any(ord(ch) < 32 for ch in tool_name):
            raise OAuthMCPError("اسم أداة MCP غير صالح.")
        if arguments is not None and not isinstance(arguments, dict):
            error = OAuthMCPError("معاملات أداة OAuth MCP يجب أن تكون كائن JSON.")
            self._record_usage("tools/call:" + tool_name, "denied", error)
            raise error

        payload = arguments if arguments is not None else {}
        try:
            encoded_arguments = json.dumps(
                payload,
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
                allow_nan=False,
            ).encode("utf-8")
        except (TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
            error = OAuthMCPError(
                "معاملات أداة OAuth MCP يجب أن تكون JSON صالحًا محدودًا."
            )
            self._record_usage("tools/call:" + tool_name, "denied", error)
            raise error from None
        if len(encoded_arguments) > _MAX_TOOL_ARGUMENT_BYTES:
            error = OAuthMCPError(
                "معاملات أداة OAuth MCP تجاوزت حد 128 KiB."
            )
            self._record_usage("tools/call:" + tool_name, "denied", error)
            raise error
        payload = arguments if arguments is not None else {}
        findings = find_outbound_secrets(payload)
        # Block only on value evidence (a detected token, key block, assignment
        # or scan failure). A sensitive field name alone is not proof that the
        # value is a credential, so it is reported but does not block the call.
        blocking = tuple(f for f in findings if f != "credential_field")
        if blocking:
            error = OAuthMCPError(
                "تم حظر معاملات أداة OAuth MCP لاحتوائها على بيانات اعتماد: "
                + ", ".join(blocking)
            )
            self._record_usage("tools/call:" + tool_name, "denied", error)
            raise error
        canonical_arguments = json.loads(encoded_arguments.decode("utf-8"))
        payload_digest = hashlib.sha256(encoded_arguments).hexdigest()
        authorization_operation = (
            f"tools/call:{tool_name}:arguments_sha256={payload_digest}"
        )

        def operation():
            try:
                return self._run_sync(
                    lambda: self._perform("tools/call", tool_name, canonical_arguments)
                )
            except OAuthMCPError:
                raise
            except Exception as exc:
                raise OAuthMCPError(
                    f"تعذر تنفيذ أداة MCP بعد تسجيل الدخول ({type(exc).__name__})."
                ) from None
        return self._run_audited_operation(
            authorization_operation,
            operation,
            audit_operation="tools/call:" + tool_name,
        )

    def has_saved_session(self) -> bool:
        return self.storage.has_saved_session()

    def clear_credentials(self) -> None:
        self._run_sync(lambda: self.storage.clear())
