"""Optional, fail-closed Python plugin execution through the Eryx WebAssembly runtime.

This module never imports plugin code into the VEIO host interpreter. Plugin source is
passed as data to a WASM guest with no network, host volumes, environment or callbacks.
The runtime is opt-in and is not a general OS-process sandbox.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable


PLUGIN_ID_RE = re.compile(r"^[a-z0-9](?:[a-z0-9.-]{0,78}[a-z0-9])?$")
VERSION_RE = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-[0-9A-Za-z.-]+)?$")
MANIFEST_NAME = "veio-plugin.json"
ENTRYPOINT_NAME = "plugin.py"

MAX_MANIFEST_BYTES = 16 * 1024
MAX_SOURCE_BYTES = 256 * 1024
MAX_INPUT_BYTES = 32 * 1024
MAX_RESULT_BYTES = 64 * 1024
MAX_STDIO_CHARS = 4_000
EXECUTION_TIMEOUT_MS = 5_000
CALLBACK_TIMEOUT_MS = 1_000
MAX_MEMORY_BYTES = 128 * 1024 * 1024


class PluginRuntimeError(RuntimeError):
    """Base error for safe plugin-runtime failures."""


class PluginValidationError(PluginRuntimeError):
    """A plugin package or its input does not meet the v1 contract."""


class PluginRuntimeUnavailable(PluginRuntimeError):
    """The optional WebAssembly runtime is not installed or cannot load."""


class PluginApprovalRequired(PluginRuntimeError):
    """The caller did not provide a positive approval for this exact execution."""


class PluginExecutionError(PluginRuntimeError):
    """A guest execution failed or returned an invalid result."""


@dataclass(frozen=True)
class PluginManifest:
    schema_version: int
    plugin_id: str
    name: str
    version: str
    api_version: str
    description: str
    entrypoint: str
    capabilities: tuple[str, ...]


@dataclass(frozen=True)
class PluginExecutionRequest:
    """Immutable approval details; hashes bind consent to exact code and input."""

    plugin_id: str
    name: str
    version: str
    source_sha256: str
    input_sha256: str
    input_bytes: int
    capabilities: tuple[str, ...]


class WasmPluginRuntime:
    """Runs single-file, capability-free Python plugins inside Eryx/WASM.

    v1 deliberately has no filesystem, network, process, environment, secret, MCP,
    UI or VEIO-tool capabilities. The optional dependency is loaded lazily.
    """

    def __init__(
        self,
        plugins_root: str | Path,
        *,
        sandbox_module=None,
    ) -> None:
        self.plugins_root = Path(plugins_root).expanduser().resolve()
        self._sandbox_module = sandbox_module

    @staticmethod
    def _reject_json_constant(value: str):
        raise ValueError(f"non-standard JSON constant: {value}")

    @classmethod
    def _encode_json(cls, value: Any, *, max_bytes: int, label: str) -> tuple[str, bytes]:
        try:
            encoded = json.dumps(
                value,
                ensure_ascii=False,
                allow_nan=False,
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        except (TypeError, ValueError, UnicodeError):
            raise PluginValidationError(f"{label} must contain finite JSON data only.") from None
        if len(encoded) > max_bytes:
            raise PluginValidationError(f"{label} exceeds the {max_bytes}-byte limit.")
        return encoded.decode("utf-8"), encoded

    @classmethod
    def _decode_manifest(cls, path: Path, plugin_id: str) -> PluginManifest:
        if path.is_symlink() or not path.is_file():
            raise PluginValidationError("Plugin manifest is missing or unsafe.")
        try:
            if path.stat().st_size > MAX_MANIFEST_BYTES:
                raise PluginValidationError("Plugin manifest is too large.")
            raw = path.read_text(encoding="utf-8")
            data = json.loads(raw, parse_constant=cls._reject_json_constant)
        except PluginValidationError:
            raise
        except (OSError, UnicodeError, ValueError, TypeError):
            raise PluginValidationError("Plugin manifest is not valid UTF-8 JSON.") from None

        required = {
            "schema_version", "id", "name", "version", "api_version",
            "description", "entrypoint", "capabilities",
        }
        if not isinstance(data, dict) or set(data) != required:
            raise PluginValidationError("Plugin manifest has missing or unsupported fields.")
        if type(data["schema_version"]) is not int or data["schema_version"] != 1:
            raise PluginValidationError("Unsupported plugin manifest schema.")
        if data["id"] != plugin_id or not isinstance(data["id"], str) or not PLUGIN_ID_RE.fullmatch(data["id"]):
            raise PluginValidationError("Plugin ID is invalid or does not match its folder.")
        if not isinstance(data["name"], str) or not data["name"].strip() or len(data["name"]) > 100:
            raise PluginValidationError("Plugin name is invalid.")
        if not isinstance(data["version"], str) or not VERSION_RE.fullmatch(data["version"]):
            raise PluginValidationError("Plugin version must use semantic version syntax.")
        if data["api_version"] != "1":
            raise PluginValidationError("Unsupported VEIO plugin API version.")
        if not isinstance(data["description"], str) or len(data["description"]) > 500:
            raise PluginValidationError("Plugin description is invalid.")
        if data["entrypoint"] != ENTRYPOINT_NAME:
            raise PluginValidationError("The v1 runtime accepts only plugin.py as its entrypoint.")
        if data["capabilities"] != []:
            raise PluginValidationError("Plugin capabilities are not available in runtime v1.")

        return PluginManifest(
            schema_version=1,
            plugin_id=data["id"],
            name=data["name"].strip(),
            version=data["version"],
            api_version="1",
            description=data["description"],
            entrypoint=ENTRYPOINT_NAME,
            capabilities=(),
        )

    def _plugin_files(self, plugin_id: str) -> tuple[PluginManifest, str, str]:
        if not isinstance(plugin_id, str) or not PLUGIN_ID_RE.fullmatch(plugin_id):
            raise PluginValidationError("Plugin ID is invalid.")
        root = self.plugins_root
        if root.is_symlink() or not root.is_dir():
            raise PluginValidationError("Plugin storage directory is unavailable or unsafe.")
        folder = root / plugin_id
        if folder.is_symlink() or not folder.is_dir():
            raise PluginValidationError("Plugin folder is missing or unsafe.")
        try:
            resolved_folder = folder.resolve(strict=True)
            if resolved_folder.parent != root:
                raise PluginValidationError("Plugin folder escapes plugin storage.")
        except (OSError, RuntimeError):
            raise PluginValidationError("Plugin folder cannot be resolved safely.") from None

        manifest = self._decode_manifest(folder / MANIFEST_NAME, plugin_id)
        source_path = folder / ENTRYPOINT_NAME
        if source_path.is_symlink() or not source_path.is_file():
            raise PluginValidationError("Plugin entrypoint is missing or unsafe.")
        try:
            if source_path.stat().st_size > MAX_SOURCE_BYTES:
                raise PluginValidationError("Plugin source exceeds the size limit.")
            source = source_path.read_text(encoding="utf-8")
        except PluginValidationError:
            raise
        except (OSError, UnicodeError):
            raise PluginValidationError("Plugin source must be a readable UTF-8 file.") from None
        if not source.strip():
            raise PluginValidationError("Plugin source is empty.")
        source_digest = hashlib.sha256(source.encode("utf-8")).hexdigest()
        return manifest, source, source_digest

    def inspect_plugin(self, plugin_id: str) -> dict[str, Any]:
        """Validate a plugin package and return safe metadata without executing it."""
        manifest, _source, digest = self._plugin_files(plugin_id)
        return {
            "id": manifest.plugin_id,
            "name": manifest.name,
            "version": manifest.version,
            "api_version": manifest.api_version,
            "description": manifest.description,
            "entrypoint": manifest.entrypoint,
            "capabilities": list(manifest.capabilities),
            "source_sha256": digest,
            "execution_enabled": False,
        }

    def _load_engine(self):
        if self._sandbox_module is not None:
            engine = self._sandbox_module
        else:
            try:
                engine = importlib.import_module("eryx")
            except Exception:
                raise PluginRuntimeUnavailable(
                    "Optional Eryx WebAssembly runtime is not installed. No unsafe fallback is available."
                ) from None
        if not callable(getattr(engine, "Sandbox", None)) or not callable(
            getattr(engine, "ResourceLimits", None)
        ):
            raise PluginRuntimeUnavailable("Installed Eryx runtime does not expose the required API.")
        return engine

    @staticmethod
    def _guest_program(source: str, input_json: str) -> str:
        # The payload is embedded as a Python string literal containing JSON, not source code.
        payload_literal = repr(input_json)
        return (
            source.rstrip()
            + "\n\n"
            + "if not callable(globals().get('main')):\n"
            + "    raise TypeError('plugin must define main(payload)')\n"
            + f"__veio_input_json = {payload_literal}\n"
            + "import json as __veio_runtime_json\n"
            + "__veio_result = main(__veio_runtime_json.loads(__veio_input_json))\n"
        )

    def execute(
        self,
        plugin_id: str,
        payload: dict[str, Any],
        *,
        authorize_request: Callable[[PluginExecutionRequest], bool] | None = None,
    ) -> dict[str, Any]:
        """Execute after explicit caller authorization for the exact code/input digest.

        The callback is the integration point for VEIO's central permission UI.
        This backend intentionally refuses to execute when no callback is supplied.
        """
        manifest, source, source_digest = self._plugin_files(plugin_id)
        if not isinstance(payload, dict):
            raise PluginValidationError("Plugin input must be a JSON object.")
        input_json, input_bytes = self._encode_json(
            payload, max_bytes=MAX_INPUT_BYTES, label="Plugin input"
        )
        request = PluginExecutionRequest(
            plugin_id=manifest.plugin_id,
            name=manifest.name,
            version=manifest.version,
            source_sha256=source_digest,
            input_sha256=hashlib.sha256(input_bytes).hexdigest(),
            input_bytes=len(input_bytes),
            capabilities=manifest.capabilities,
        )
        if authorize_request is None:
            raise PluginApprovalRequired("A central approval callback is required before execution.")
        try:
            approved = authorize_request(request)
        except Exception:
            raise PluginApprovalRequired("The central approval request failed; execution was blocked.") from None
        if approved is not True:
            raise PluginApprovalRequired("Execution was not approved; no plugin code was run.")

        engine = self._load_engine()
        try:
            limits = engine.ResourceLimits(
                execution_timeout_ms=EXECUTION_TIMEOUT_MS,
                callback_timeout_ms=CALLBACK_TIMEOUT_MS,
                max_memory_bytes=MAX_MEMORY_BYTES,
            )
            sandbox = engine.Sandbox(
                language="python",
                resource_limits=limits,
                network=None,
                callbacks=None,
                mcp=None,
                secrets=None,
                env=None,
                volumes=None,
                result_variable="__veio_result",
            )
            result = sandbox.execute(self._guest_program(source, input_json))
        except Exception as exc:
            raise PluginExecutionError(
                f"Plugin execution failed ({type(exc).__name__}); guest details were withheld."
            ) from None

        result_error = getattr(result, "result_error", None)
        if result_error:
            raise PluginExecutionError("Plugin did not return a JSON-serializable result.")
        if not hasattr(result, "result"):
            raise PluginExecutionError("The WebAssembly runtime returned an invalid result object.")
        plugin_result = result.result
        try:
            _result_json, result_bytes = self._encode_json(
                plugin_result, max_bytes=MAX_RESULT_BYTES, label="Plugin result"
            )
        except PluginValidationError:
            raise PluginExecutionError("Plugin result is not bounded JSON data.") from None

        return {
            "plugin_id": manifest.plugin_id,
            "plugin_version": manifest.version,
            "result": plugin_result,
            "stdout": str(getattr(result, "stdout", "") or "")[:MAX_STDIO_CHARS],
            "stderr": str(getattr(result, "stderr", "") or "")[:MAX_STDIO_CHARS],
            "duration_ms": getattr(result, "duration_ms", None),
            "peak_memory_bytes": getattr(result, "peak_memory_bytes", None),
            "source_sha256": source_digest,
            "input_sha256": request.input_sha256,
            "result_bytes": len(result_bytes),
            "runtime": "eryx-wasm",
            "capabilities": [],
        }
