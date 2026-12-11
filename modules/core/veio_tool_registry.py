"""Python-native, scoped and schema-aware tool contracts for VEIO.

This module adapts the registry concepts used by DeepSeek Harness without
importing its TypeScript runtime or executing untrusted plugin code.
"""
from __future__ import annotations

import json
import threading
import uuid
from dataclasses import dataclass
from typing import Any, Callable, Iterable


class ToolRegistryError(ValueError):
    """Invalid tool definition, schema, or registry operation."""


def _json_copy(value: Any, limit: int = 256_000) -> Any:
    try:
        raw = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        if len(raw.encode("utf-8")) > limit:
            raise ToolRegistryError("JSON payload exceeds the configured size limit")
        return json.loads(raw)
    except (TypeError, ValueError, UnicodeError) as exc:
        if isinstance(exc, ToolRegistryError):
            raise
        raise ToolRegistryError("tool data must be finite JSON-compatible values") from exc


def validate_schema(value: Any, schema: dict[str, Any], path: str = "$", depth: int = 0) -> None:
    """Validate the deliberately bounded JSON-schema subset supported by VEIO."""
    allowed = {
        "type", "properties", "required", "additionalProperties", "items", "enum",
        "minLength", "maxLength", "minItems", "maxItems", "minimum", "maximum",
    }
    if not isinstance(schema, dict) or depth > 24:
        raise ToolRegistryError(f"invalid schema at {path}")
    unknown = set(schema) - allowed
    if unknown:
        raise ToolRegistryError(f"unsupported schema keyword at {path}: {sorted(unknown)[0]}")

    kinds = {
        "object": lambda x: isinstance(x, dict),
        "array": lambda x: isinstance(x, list),
        "string": lambda x: isinstance(x, str),
        "integer": lambda x: isinstance(x, int) and not isinstance(x, bool),
        "number": lambda x: isinstance(x, (int, float)) and not isinstance(x, bool),
        "boolean": lambda x: isinstance(x, bool),
        "null": lambda x: x is None,
    }
    expected = schema.get("type")
    if expected is not None and (expected not in kinds or not kinds[expected](value)):
        raise ToolRegistryError(f"{path} must be {expected}")
    if "enum" in schema and value not in schema["enum"]:
        raise ToolRegistryError(f"{path} is not an allowed value")

    if isinstance(value, dict):
        properties = schema.get("properties", {})
        if not isinstance(properties, dict):
            raise ToolRegistryError(f"invalid properties schema at {path}")
        for key in schema.get("required", []):
            if key not in value:
                raise ToolRegistryError(f"{path}.{key} is required")
        extra = set(value) - set(properties)
        additional = schema.get("additionalProperties", True)
        if extra and additional is False:
            raise ToolRegistryError(f"{path}.{sorted(extra)[0]} is not allowed")
        for key, child in value.items():
            child_schema = properties.get(key, additional if isinstance(additional, dict) else None)
            if child_schema is not None:
                validate_schema(child, child_schema, f"{path}.{key}", depth + 1)
    elif isinstance(value, list):
        if len(value) < int(schema.get("minItems", 0)):
            raise ToolRegistryError(f"{path} has too few items")
        if "maxItems" in schema and len(value) > int(schema["maxItems"]):
            raise ToolRegistryError(f"{path} has too many items")
        if "items" in schema:
            for i, child in enumerate(value):
                validate_schema(child, schema["items"], f"{path}[{i}]", depth + 1)
    elif isinstance(value, str):
        if len(value) < int(schema.get("minLength", 0)):
            raise ToolRegistryError(f"{path} is too short")
        if "maxLength" in schema and len(value) > int(schema["maxLength"]):
            raise ToolRegistryError(f"{path} is too long")
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            raise ToolRegistryError(f"{path} is below its minimum")
        if "maximum" in schema and value > schema["maximum"]:
            raise ToolRegistryError(f"{path} is above its maximum")


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    description: str
    execute: Callable[[dict[str, Any]], Any]
    parameters_schema: dict[str, Any] | None = None
    output_schema: dict[str, Any] | None = None
    risk: str = "read"
    permission: str = ""
    parallel_safe: bool = False
    exclusive_group: str = ""
    owner: str = "core"
    legacy_tool: Any = None

    def __post_init__(self) -> None:
        if not self.name or len(self.name) > 128 or any(ord(c) < 32 for c in self.name):
            raise ToolRegistryError("invalid tool name")
        if not callable(self.execute):
            raise ToolRegistryError(f"tool {self.name} has no executable handler")
        if self.risk not in {"read", "write", "costly", "high", "critical"}:
            raise ToolRegistryError(f"tool {self.name} has an invalid risk level")
        if self.parameters_schema is not None:
            if not isinstance(self.parameters_schema, dict) or self.parameters_schema.get("type") != "object":
                raise ToolRegistryError("tool parameters schema must be an object schema")
        if self.output_schema is not None and not isinstance(self.output_schema, dict):
            raise ToolRegistryError("tool output schema must be an object")

    @classmethod
    def from_legacy(cls, tool: Any, owner: str = "legacy") -> "ToolDefinition":
        handler = getattr(tool, "fn", None)
        name = str(getattr(tool, "name", "")).strip()
        if not name or not callable(handler):
            raise ToolRegistryError("legacy tool must expose name and callable fn")
        parameters_schema = getattr(tool, "parameters_schema", None)
        if parameters_schema is None:
            # Legacy VEIO tools publish parameter names but not JSON types. Preserve
            # compatibility while rejecting hallucinated/unknown parameter keys.
            declared = getattr(tool, "params", {})
            if isinstance(declared, dict):
                parameters_schema = {
                    "type": "object",
                    "properties": {str(key): {} for key in declared},
                    "additionalProperties": False,
                }
        return cls(
            name=name,
            description=str(getattr(tool, "description", "")),
            execute=handler,
            parameters_schema=parameters_schema,
            output_schema=getattr(tool, "output_schema", None),
            risk=str(getattr(tool, "risk", "read")),
            permission=str(getattr(tool, "permission", "")),
            parallel_safe=bool(getattr(tool, "parallel_safe", False)),
            exclusive_group=str(getattr(tool, "exclusive_group", "")),
            owner=owner,
            legacy_tool=tool,
        )


class _Registration:
    def __init__(self, registry: "ToolRegistry", scope: str, name: str, token: str):
        self.registry, self.scope, self.name, self.token = registry, scope, name, token
        self.closed = False

    def close(self) -> bool:
        if self.closed:
            return False
        self.closed = True
        return self.registry._unregister(self.scope, self.name, self.token)

    def __enter__(self) -> "_Registration":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()


class ToolRegistry:
    """Hierarchical tool registry with scoped overrides and intersecting restrictions."""
    ROOT = "root"

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._parents: dict[str, str | None] = {self.ROOT: None}
        self._tools: dict[str, dict[str, tuple[str, ToolDefinition]]] = {self.ROOT: {}}
        self._restrictions: dict[str, dict[str, tuple[frozenset[str] | None, frozenset[str]]]] = {}
        self._listeners: list[Callable[[dict[str, Any]], None]] = []
        self._group_locks: dict[str, threading.RLock] = {}

    def create_scope(self, scope: str, parent: str = ROOT) -> None:
        scope = str(scope).strip()
        with self._lock:
            if not scope or scope == self.ROOT or scope in self._parents:
                raise ToolRegistryError("scope is empty, reserved, or already exists")
            if parent not in self._parents:
                raise ToolRegistryError(f"unknown parent scope: {parent}")
            self._parents[scope] = parent
            self._tools[scope] = {}

    def subscribe(self, callback: Callable[[dict[str, Any]], None]) -> Callable[[], None]:
        if not callable(callback):
            raise TypeError("callback must be callable")
        with self._lock:
            self._listeners.append(callback)
        def dispose() -> None:
            with self._lock:
                if callback in self._listeners:
                    self._listeners.remove(callback)
        return dispose

    def _emit(self, event: dict[str, Any]) -> None:
        with self._lock:
            listeners = list(self._listeners)
        for listener in listeners:
            try:
                listener(dict(event))
            except Exception:
                continue

    def register(self, tool: ToolDefinition | Any, scope: str = ROOT) -> _Registration:
        definition = tool if isinstance(tool, ToolDefinition) else ToolDefinition.from_legacy(tool)
        with self._lock:
            if scope not in self._tools:
                raise ToolRegistryError(f"unknown scope: {scope}")
            if definition.name in self._tools[scope]:
                raise ToolRegistryError(f"duplicate tool in scope: {definition.name}")
            token = uuid.uuid4().hex
            self._tools[scope][definition.name] = (token, definition)
        self._emit({"event": "tool.registered", "scope": scope, "tool": definition.name})
        return _Registration(self, scope, definition.name, token)

    def _unregister(self, scope: str, name: str, token: str) -> bool:
        with self._lock:
            current = self._tools.get(scope, {}).get(name)
            if current is None or current[0] != token:
                return False
            del self._tools[scope][name]
        self._emit({"event": "tool.unregistered", "scope": scope, "tool": name})
        return True

    def restrict(self, scope: str, allow: Iterable[str] | None = None,
                 deny: Iterable[str] = ()) -> Callable[[], None]:
        with self._lock:
            if scope not in self._parents:
                raise ToolRegistryError(f"unknown scope: {scope}")
            token = uuid.uuid4().hex
            mask = None if allow is None else frozenset(map(str, allow))
            denied = frozenset(map(str, deny))
            self._restrictions.setdefault(scope, {})[token] = (mask, denied)
        self._emit({"event": "tool.restricted", "scope": scope})
        closed = False
        def dispose() -> None:
            nonlocal closed
            if closed:
                return
            closed = True
            with self._lock:
                self._restrictions.get(scope, {}).pop(token, None)
            self._emit({"event": "tool.restriction_removed", "scope": scope})
        return dispose

    def _scope_chain(self, scope: str) -> list[str]:
        if scope not in self._parents:
            raise ToolRegistryError(f"unknown scope: {scope}")
        chain: list[str] = []
        current: str | None = scope
        while current is not None:
            chain.append(current)
            current = self._parents[current]
        return chain

    def get_all(self, scope: str = ROOT) -> list[ToolDefinition]:
        with self._lock:
            chain = self._scope_chain(scope)
            found: dict[str, ToolDefinition] = {}
            for current in chain:
                for name, (_, definition) in self._tools[current].items():
                    found.setdefault(name, definition)
            allow_masks: list[frozenset[str]] = []
            denied: set[str] = set()
            for current in chain:
                for allow, deny in self._restrictions.get(current, {}).values():
                    if allow is not None:
                        allow_masks.append(allow)
                    denied.update(deny)
            visible = set(found)
            for mask in allow_masks:
                visible.intersection_update(mask)
            visible.difference_update(denied)
            return [found[name] for name in sorted(visible)]

    def get(self, name: str, scope: str = ROOT) -> ToolDefinition | None:
        return next((item for item in self.get_all(scope) if item.name == name), None)

    def validate(self, name: str, args: Any, scope: str = ROOT) -> dict[str, Any]:
        definition = self.get(name, scope)
        if definition is None:
            raise ToolRegistryError(f"unknown or unavailable tool: {name}")
        safe = _json_copy(args, 64_000)
        if not isinstance(safe, dict):
            raise ToolRegistryError("tool arguments must be a JSON object")
        if definition.parameters_schema is not None:
            validate_schema(safe, definition.parameters_schema)
        return safe

    def validate_result(self, name: str, result: Any, scope: str = ROOT) -> Any:
        definition = self.get(name, scope)
        if definition is None:
            raise ToolRegistryError(f"unknown or unavailable tool: {name}")
        safe = _json_copy(result)
        if definition.output_schema is not None:
            validate_schema(safe, definition.output_schema)
        return safe

    def as_legacy_map(self, scope: str = ROOT) -> dict[str, Any]:
        return {item.name: item.legacy_tool if item.legacy_tool is not None else item
                for item in self.get_all(scope)}

    def _execute_definition(
        self,
        definition: ToolDefinition,
        safe_args: dict[str, Any],
        scope: str,
        permission_check: Callable[[ToolDefinition, dict[str, Any]], bool] | None = None,
    ) -> Any:
        if permission_check is not None and not permission_check(definition, safe_args):
            raise PermissionError(f"tool execution denied: {definition.name}")
        lock = None
        if not definition.parallel_safe:
            key = definition.exclusive_group or f"tool:{definition.name}"
            with self._lock:
                lock = self._group_locks.setdefault(key, threading.RLock())
        self._emit({"event": "tool.call_started", "scope": scope, "tool": definition.name,
                    "owner": definition.owner})
        try:
            if lock is None:
                result = definition.execute(safe_args)
            else:
                with lock:
                    result = definition.execute(safe_args)
            safe_result = self.validate_result(definition.name, result, scope)
            self._emit({"event": "tool.call_completed", "scope": scope, "tool": definition.name})
            return safe_result
        except Exception as exc:
            self._emit({"event": "tool.call_failed", "scope": scope, "tool": definition.name,
                        "error_type": type(exc).__name__})
            raise

    def execute(self, name: str, args: Any, scope: str = ROOT,
                permission_check: Callable[[ToolDefinition, dict[str, Any]], bool] | None = None) -> Any:
        definition = self.get(name, scope)
        if definition is None:
            raise ToolRegistryError(f"unknown or unavailable tool: {name}")
        safe_args = self.validate(name, args, scope)
        return self._execute_definition(definition, safe_args, scope, permission_check)

    def execute_prevalidated(
        self, name: str, args: dict[str, Any], scope: str = ROOT,
        permission_check: Callable[[ToolDefinition, dict[str, Any]], bool] | None = None,
    ) -> Any:
        """Execute the exact dict returned by validate(), preserving action identity.

        This narrow path is for ToolAgent's effect-time permission fingerprint:
        if the handler mutates the admitted arguments, the same object changes and
        the one-shot approval no longer matches. Callers must not share this dict.
        """
        definition = self.get(name, scope)
        if definition is None:
            raise ToolRegistryError(f"unknown or unavailable tool: {name}")
        if not isinstance(args, dict):
            raise ToolRegistryError("prevalidated arguments must be an object")
        try:
            encoded = json.dumps(args, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        except (TypeError, ValueError, UnicodeError) as exc:
            raise ToolRegistryError("prevalidated arguments are not finite JSON data") from exc
        if len(encoded.encode("utf-8")) > 64_000:
            raise ToolRegistryError("prevalidated arguments exceed the size limit")
        if definition.parameters_schema is not None:
            validate_schema(args, definition.parameters_schema)
        return self._execute_definition(definition, args, scope, permission_check)

    @classmethod
    def from_legacy(cls, tools: Iterable[Any]) -> "ToolRegistry":
        registry = cls()
        # Match legacy dict construction: when duplicates exist, the last definition wins.
        by_name = {str(getattr(tool, "name", "")): tool for tool in tools}
        for tool in by_name.values():
            registry.register(tool)
        return registry


__all__ = ["ToolDefinition", "ToolRegistry", "ToolRegistryError", "validate_schema"]
