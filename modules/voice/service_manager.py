"""Bounded process manager for LUNA's optional local voice sidecars.

Only fixed module commands are launched. Shell execution is never used. The
OpenAI-compatible gateway binds to loopback and is started before LiveKit/Pipecat.

Process ownership is tracked in the shared voice service registry, so the
capability tools and the chat-command manager can never spawn the same sidecar
twice inside one app process.
"""
from __future__ import annotations

import atexit
import importlib.util
import json
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

try:
    from modules.voice.service_registry import REGISTRY as _SHARED_REGISTRY
except ImportError:  # pragma: no cover - flat layout fallback
    try:
        from voice.service_registry import REGISTRY as _SHARED_REGISTRY
    except ImportError:
        _SHARED_REGISTRY = None

_OWNER = "capability_runtime"


class VoiceServiceError(RuntimeError):
    """A local LUNA voice sidecar could not be started or stopped safely."""


class VoiceServiceManager:
    """Start/stop only the known LUNA voice sidecars in the current app process."""

    _SIDECARS = {"livekit", "pipecat"}

    def __init__(self, project_root: str | Path, env=None):
        self.project_root = Path(project_root).expanduser().resolve()
        self.env = os.environ if env is None else env
        self._processes: dict[str, subprocess.Popen] = {}
        self._lock = threading.RLock()
        atexit.register(self.stop_all)

    @staticmethod
    def _available(module: str) -> bool:
        try:
            return importlib.util.find_spec(module) is not None
        except (ImportError, ModuleNotFoundError, ValueError):
            return False

    def _value(self, name: str, default: str = "") -> str:
        return str(self.env.get(name, default) or "").strip()

    def _gateway_port(self) -> int:
        try:
            value = int(self._value("LOKY_VOICE_GATEWAY_PORT", "8765"))
        except ValueError:
            raise VoiceServiceError("LOKY_VOICE_GATEWAY_PORT must be a number.") from None
        if not 1024 <= value <= 65535:
            raise VoiceServiceError("LOKY_VOICE_GATEWAY_PORT must be between 1024 and 65535.")
        return value

    @staticmethod
    def _port_in_use(port: int) -> bool:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.25):
                return True
        except OSError:
            return False

    def _process_state(self, name: str) -> dict[str, Any]:
        process = self._processes.get(name)
        if process is None:
            if _SHARED_REGISTRY is not None:
                shared = _SHARED_REGISTRY.alive(name)
                if shared is not None:
                    return {"state": "running", "pid": shared.pid}
            return {"state": "not_managed", "pid": None}
        code = process.poll()
        if code is None:
            return {"state": "running", "pid": process.pid}
        return {"state": "stopped", "pid": process.pid, "exit_code": code}

    def status(self) -> dict[str, Any]:
        with self._lock:
            return {
                "gateway": self._process_state("gateway"),
                "livekit": self._process_state("livekit"),
                "pipecat": self._process_state("pipecat"),
                "gateway_url": f"http://127.0.0.1:{self._gateway_port()}/health",
                "pipecat_client_url": "http://127.0.0.1:7860/client",
            }

    def _spawn(self, name: str, command: list[str], env: dict[str, str]) -> subprocess.Popen:
        existing = self._processes.get(name)
        if existing is not None and existing.poll() is None:
            return existing
        try:
            process = subprocess.Popen(
                command,
                cwd=str(self.project_root),
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                shell=False,
                close_fds=True,
                creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0),
            )
        except OSError as exc:
            raise VoiceServiceError(f"تعذر تشغيل خدمة {name} ({type(exc).__name__}).") from None
        self._processes[name] = process
        if _SHARED_REGISTRY is not None:
            _SHARED_REGISTRY.register(name, process, _OWNER)
        time.sleep(0.35)
        if process.poll() is not None:
            self._processes.pop(name, None)
            if _SHARED_REGISTRY is not None:
                _SHARED_REGISTRY.release(name, _OWNER)
            raise VoiceServiceError(
                f"خدمة {name} أغلقت نفسها أثناء الإقلاع (exit code {process.returncode}). راجع تثبيت الحزم والإعدادات."
            )
        return process

    def _wait_gateway(self, timeout: float = 5.0) -> None:
        port = self._gateway_port()
        url = f"http://127.0.0.1:{port}/health"
        deadline = time.monotonic() + max(0.5, min(float(timeout), 8.0))
        last_error = "لم ترد البوابة بعد."
        while time.monotonic() < deadline:
            process = self._processes.get("gateway")
            if process is not None and process.poll() is not None:
                raise VoiceServiceError("بوابة LUNA توقفت أثناء الإقلاع.")
            try:
                with urllib.request.urlopen(url, timeout=0.5) as response:
                    payload = json.loads(response.read(4096).decode("utf-8"))
                if payload.get("ok") is True:
                    return
                last_error = "بوابة LUNA بدأت لكن مزود النموذج غير جاهز."
            except (OSError, ValueError, urllib.error.URLError) as exc:
                last_error = type(exc).__name__
            time.sleep(0.2)
        raise VoiceServiceError(
            "بوابة LUNA لم تصبح جاهزة. تأكد من إعداد مزود النموذج وLOKY_VOICE_GATEWAY_TOKEN. "
            f"التفصيل: {last_error}"
        )

    def _ensure_gateway(self) -> str:
        token = self._value("LOKY_VOICE_GATEWAY_TOKEN")
        if len(token) < 24:
            raise VoiceServiceError("اضبط LOKY_VOICE_GATEWAY_TOKEN برمز عشوائي لا يقل عن 24 حرفًا.")
        if not self._available("fastapi") or not self._available("uvicorn"):
            raise VoiceServiceError("ثبّت requirements-voice-gateway.txt أولًا.")
        port = self._gateway_port()
        if _SHARED_REGISTRY is not None:
            shared = _SHARED_REGISTRY.alive("gateway")
            if shared is not None:
                # Another VEIO facade already runs the gateway; trust its health endpoint.
                self._wait_gateway(timeout=2.0)
                return "external"
        with self._lock:
            state = self._process_state("gateway")
            if state["state"] == "running":
                self._wait_gateway()
                return "running"
            if self._port_in_use(port):
                # An independently managed local gateway is acceptable if its health endpoint is ready.
                self._wait_gateway(timeout=2.0)
                return "external"
            env = dict(self.env)
            env["LOKY_VOICE_GATEWAY_HOST"] = "127.0.0.1"
            env["LOKY_VOICE_GATEWAY_PORT"] = str(port)
            self._spawn(
                "gateway",
                [sys.executable, "-m", "modules.voice.luna_voice_gateway"],
                env,
            )
            self._wait_gateway()
            return "started"

    def start(self, service: str) -> dict[str, Any]:
        name = str(service or "").strip().lower()
        if name not in self._SIDECARS:
            raise VoiceServiceError("الخدمة المطلوبة يجب أن تكون livekit أو pipecat.")
        with self._lock:
            existing = self._process_state(name)
        if existing["state"] == "running":
            gateway_state = "unknown"
            if _SHARED_REGISTRY is not None and _SHARED_REGISTRY.alive("gateway") is not None:
                gateway_state = "running"
            else:
                try:
                    gateway_state = "external" if self._port_in_use(self._gateway_port()) else "not_managed"
                except VoiceServiceError:
                    gateway_state = "unknown"
            return {"service": name, "state": "already_running", "pid": existing["pid"],
                    "gateway": gateway_state}
        if name == "livekit":
            if not self._available("livekit.agents") or not self._available("livekit.plugins.openai"):
                raise VoiceServiceError("ثبّت requirements-livekit.txt أولًا.")
            missing = [key for key in ("LIVEKIT_URL", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET")
                       if not self._value(key)]
            if missing:
                raise VoiceServiceError("إعداد LiveKit ناقص في .env: " + ", ".join(missing))
        else:
            if sys.version_info < (3, 11):
                raise VoiceServiceError("Pipecat 1.18 يحتاج Python 3.11 أو أحدث. استخدم بيئة Python 3.11+ لتشغيل هذا الخادم.")
            if not self._available("pipecat") or not self._available("aiortc"):
                raise VoiceServiceError("ثبّت requirements-pipecat.txt أولًا في Python 3.11+.")
            if not self._available("fastapi") or not self._available("uvicorn"):
                raise VoiceServiceError("بوابة الصوت تحتاج requirements-voice-gateway.txt.")
            if self._port_in_use(7860):
                raise VoiceServiceError("المنفذ 7860 مستخدم بالفعل؛ أوقف خادم Pipecat الآخر أولًا.")

        gateway_state = self._ensure_gateway()
        with self._lock:
            existing = self._process_state(name)
            if existing["state"] == "running":
                return {"service": name, "state": "already_running", "pid": existing["pid"],
                        "gateway": gateway_state}
            env = dict(self.env)
            if name == "livekit":
                command = [sys.executable, "-m", "modules.voice.livekit_agent", "dev"]
            else:
                command = [sys.executable, "-m", "modules.voice.pipecat_agent",
                           "--host", "127.0.0.1", "--port", "7860"]
            process = self._spawn(name, command, env)
            result = {"service": name, "state": "started", "pid": process.pid,
                      "gateway": gateway_state}
            if name == "pipecat":
                result["client_url"] = "http://127.0.0.1:7860/client"
            return result

    def _stop_one(self, name: str) -> dict[str, Any]:
        process = self._processes.get(name)
        if process is None:
            return {"service": name, "state": "not_managed"}
        if process.poll() is not None:
            self._processes.pop(name, None)
            if _SHARED_REGISTRY is not None:
                _SHARED_REGISTRY.release(name, _OWNER)
            return {"service": name, "state": "already_stopped", "exit_code": process.returncode}
        process.terminate()
        try:
            process.wait(timeout=3.0)
        except subprocess.TimeoutExpired:
            process.kill()
            try:
                process.wait(timeout=2.0)
            except subprocess.TimeoutExpired:
                return {"service": name, "state": "stop_failed", "pid": process.pid}
        self._processes.pop(name, None)
        if _SHARED_REGISTRY is not None:
            _SHARED_REGISTRY.release(name, _OWNER)
        return {"service": name, "state": "stopped", "pid": process.pid}

    def stop(self, service: str) -> list[dict[str, Any]]:
        name = str(service or "").strip().lower()
        if name == "all":
            names = ("pipecat", "livekit", "gateway")
        elif name in {"gateway", "livekit", "pipecat"}:
            names = (name,)
        else:
            raise VoiceServiceError("اختر all أو gateway أو livekit أو pipecat.")
        with self._lock:
            return [self._stop_one(item) for item in names]

    def stop_all(self) -> None:
        try:
            self.stop("all")
        except Exception:
            pass

    def tool_specs(self) -> list[dict[str, Any]]:
        return [
            {
                "name": "luna_voice_services_status",
                "description": "Show LUNA-managed LiveKit, Pipecat and local gateway process status. Does not start or stop anything.",
                "params": {},
                "risk": "read",
                "always_confirm": False,
                "local_only": True,
                "fn": lambda _args: json.dumps(self.status(), ensure_ascii=False, indent=2),
            },
            {
                "name": "start_luna_voice_service",
                "description": "Start the optional LiveKit or Pipecat LUNA voice sidecar. Starts and checks the loopback model gateway first. Requires network approval and explicit user confirmation.",
                "params": {"service": "livekit or pipecat"},
                "risk": "costly",
                "always_confirm": True,
                "permission": "network",
                "local_only": False,
                "fn": lambda args: json.dumps(self.start(str(args.get("service", ""))), ensure_ascii=False),
            },
            {
                "name": "stop_luna_voice_service",
                "description": "Stop a LUNA-managed voice service or all voice services. Does not terminate processes started outside LUNA. Requires explicit user confirmation.",
                "params": {"service": "all, gateway, livekit, or pipecat"},
                "risk": "write",
                "always_confirm": True,
                "permission": "shell",
                "local_only": True,
                "fn": lambda args: json.dumps(self.stop(str(args.get("service", ""))), ensure_ascii=False),
            },
        ]
