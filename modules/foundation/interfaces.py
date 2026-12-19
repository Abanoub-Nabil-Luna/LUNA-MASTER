# -*- coding: utf-8 -*-
"""Structural ports for VEIO shared runtime services.

These protocols describe existing owners. They do not create service instances,
move user data, or make separate stores interchangeable.
"""
from __future__ import annotations

from typing import Any, Callable, Protocol, runtime_checkable


@runtime_checkable
class EventBusPort(Protocol):
    def publish(self, name: str, payload: dict | None = None, source: str = "") -> Any: ...
    def subscribe(self, name: str, callback: Callable[[Any], None]) -> Callable[[], None]: ...


@runtime_checkable
class PermissionManagerPort(Protocol):
    def is_allowed(self, permission: str, description: str | None = None) -> bool: ...
    def authorize(self, permission: str, description: str | None = None) -> Any: ...


@runtime_checkable
class ExecutionGatePort(Protocol):
    def check(self, permission: str, description: str = "", origin: str = "agent") -> bool: ...
    def require(self, permission: str, description: str = "", origin: str = "agent") -> None: ...


@runtime_checkable
class ContextMemoryPort(Protocol):
    """Conversation-context builder; explicitly not a durable memory store."""
    def build(self, conversation: list, query: str = "", **kwargs: Any) -> Any: ...


@runtime_checkable
class ModelRouterPort(Protocol):
    @property
    def provider(self) -> str: ...
    def complete(self, messages: list[dict[str, Any]], **kwargs: Any) -> Any: ...
    def status(self) -> dict[str, Any]: ...
    def is_ready(self, purpose: str | None = None) -> bool: ...


@runtime_checkable
class ToolRegistryPort(Protocol):
    def register(self, tool: Any, scope: str = "root") -> Any: ...
    def get(self, name: str, scope: str = "root") -> Any: ...
    def get_all(self, scope: str = "root") -> list[Any]: ...
    def validate(self, name: str, args: Any, scope: str = "root") -> dict: ...
    def execute(self, name: str, args: Any, scope: str = "root", **kwargs: Any) -> Any: ...
    def as_legacy_map(self, scope: str = "root") -> dict[str, Any]: ...


@runtime_checkable
class ApprovalInboxPort(Protocol):
    """Approval request facade sharing the app's EventBus and PermissionManager."""
    @property
    def bus(self) -> EventBusPort: ...
    @property
    def permissions(self) -> PermissionManagerPort: ...


@runtime_checkable
class DurableRunnerPort(Protocol):
    """Durable task runner bound to the application's EventBus."""
    @property
    def bus(self) -> EventBusPort: ...


@runtime_checkable
class JsonSnapshotStorePort(Protocol):
    """One JSON snapshot store; not a substitute for SQLite event journals."""
    def read(self) -> Any: ...
    def write(self, value: Any) -> None: ...


@runtime_checkable
class IntegrityCheckedJournalPort(Protocol):
    """Append-only SQLite journal exposing integrity diagnostics and orderly close."""
    def integrity_report(self) -> dict[str, Any]: ...
    def close(self) -> None: ...


@runtime_checkable
class ConfigurationPort(Protocol):
    """Schema validation and bounded loading over the existing config helpers."""
    def validate(self, schema: dict, values: dict | None = None) -> tuple[dict, list[str]]: ...
    def load(self, path: Any, schema: dict) -> tuple[dict, list[str]]: ...


@runtime_checkable
class SettingsPort(Protocol):
    def get(self, key: str, default: Any = None) -> Any: ...
    def snapshot(self) -> dict[str, Any]: ...
    def set(self, key: str, value: Any) -> None: ...


@runtime_checkable
class ServiceRegistryPort(Protocol):
    def register(self, manifest: Any, factory: Callable[[], Any] | None = None) -> None: ...
    def get(self, module_id: str) -> Any: ...
    def ids(self) -> list[str]: ...
    def initialize_all(self) -> dict: ...
    def stop_all(self) -> None: ...


@runtime_checkable
class StructuredLoggerPort(Protocol):
    def info(self, message: str, **fields: Any) -> None: ...
    def warning(self, message: str, **fields: Any) -> None: ...
    def error(self, message: str, error_code: str = "", **fields: Any) -> None: ...


def require_port(value: Any, contract: type, label: str) -> Any:
    """Fail early when a supplied runtime object does not satisfy a shared port."""
    if not isinstance(value, contract):
        raise TypeError(f"{label} does not satisfy {contract.__name__}")
    return value


__all__ = [
    "EventBusPort",
    "PermissionManagerPort",
    "ExecutionGatePort",
    "ModelRouterPort",
    "ContextMemoryPort",
    "ApprovalInboxPort",
    "DurableRunnerPort",
    "ToolRegistryPort",
    "JsonSnapshotStorePort",
    "IntegrityCheckedJournalPort",
    "SettingsPort",
    "ConfigurationPort",
    "ServiceRegistryPort",
    "StructuredLoggerPort",
    "require_port",
]
