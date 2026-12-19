# -*- coding: utf-8 -*-
"""Runtime identity and port checks for the VEIO desktop composition root."""
from __future__ import annotations

from typing import Any

from modules.foundation.interfaces import (
    ApprovalInboxPort,
    ConfigurationPort,
    ContextMemoryPort,
    DurableRunnerPort,
    EventBusPort,
    ExecutionGatePort,
    JsonSnapshotStorePort,
    IntegrityCheckedJournalPort,
    ModelRouterPort,
    PermissionManagerPort,
    ServiceRegistryPort,
    SettingsPort,
    StructuredLoggerPort,
    ToolRegistryPort,
    require_port,
)


class RuntimeWiringError(RuntimeError):
    """Raised when application components do not share their declared owner."""


def _require_same_instance(
    *,
    component_name: str,
    component: Any,
    attribute: str,
    expected: Any,
) -> None:
    actual = getattr(component, attribute, None)
    if actual is not expected:
        raise RuntimeWiringError(
            f"{component_name}.{attribute} must be the shared application instance"
        )


def assert_tool_agent_contract(agent: Any) -> dict[str, bool]:
    """Verify ToolAgent exposes exactly the tools owned by its scoped registry."""
    registry = getattr(agent, "tool_registry", None)
    scope = getattr(agent, "tool_scope", "root")
    tools = getattr(agent, "tools", None)
    try:
        require_port(registry, ToolRegistryPort, "tool_agent.tool_registry")
    except TypeError as exc:
        raise RuntimeWiringError(str(exc)) from exc
    if not isinstance(tools, dict):
        raise RuntimeWiringError("tool_agent.tools must be the registry's legacy mapping")
    expected = registry.as_legacy_map(scope)
    if set(tools) != set(expected) or any(
        tools[name] is not expected[name] for name in expected
    ):
        raise RuntimeWiringError("tool_agent.tools diverged from its scoped ToolRegistry")
    return {"tool_agent_uses_its_scoped_registry": True}


def assert_integrity_journal_contract(journal: Any, name: str = "journal") -> dict[str, Any]:
    """Check the append-only journal interface and expose its actual integrity state.

    An integrity failure is reported, not raised, so an optional damaged journal
    does not prevent VEIO from opening when its compatibility snapshot remains.
    """
    try:
        require_port(journal, IntegrityCheckedJournalPort, name)
    except TypeError as exc:
        raise RuntimeWiringError(str(exc)) from exc
    try:
        report = journal.integrity_report()
    except Exception as exc:
        return {
            "port_valid": True,
            "integrity_report_available": False,
            "integrity_ok": False,
            "error_type": type(exc).__name__,
        }
    if not isinstance(report, dict) or type(report.get("ok")) is not bool:
        raise RuntimeWiringError(
            f"{name}.integrity_report must return a dictionary with boolean 'ok'"
        )
    return {
        "port_valid": True,
        "integrity_report_available": True,
        "integrity_ok": report["ok"],
    }


def assert_shared_runtime(
    *,
    bus: Any,
    permissions: Any,
    execution_gate: Any = None,
    gate_facade: Any = None,
    event_bridge: Any = None,
    agent_runtime: Any = None,
    agent_lifecycle: Any = None,
    background_host: Any = None,
    task_board: Any = None,
    registry: Any = None,
    logger: Any = None,
    model_router: Any = None,
    provider_adapter: Any = None,
    context_adapter: Any = None,
    context_builder: Any = None,
    settings_adapter: Any = None,
    settings_owner: Any = None,
    json_store: Any = None,
    configuration_adapter: Any = None,
    journals: dict[str, Any] | None = None,
    tool_agent: Any = None,
) -> dict[str, bool]:
    """Check interface conformance and identities that must share application owners."""
    checks: dict[str, bool] = {}

    for value, contract, label, key in (
        (bus, EventBusPort, "event_bus", "event_bus_port"),
        (permissions, PermissionManagerPort, "permission_manager", "permission_manager_port"),
    ):
        try:
            require_port(value, contract, label)
        except TypeError as exc:
            raise RuntimeWiringError(str(exc)) from exc
        checks[key] = True

    if execution_gate is not None:
        try:
            require_port(execution_gate, ExecutionGatePort, "execution_gate")
        except TypeError as exc:
            raise RuntimeWiringError(str(exc)) from exc
        _require_same_instance(
            component_name="execution_gate",
            component=execution_gate,
            attribute="permissions",
            expected=permissions,
        )
        checks["execution_gate_uses_shared_permissions"] = True

    if gate_facade is not None:
        gate_getter = getattr(gate_facade, "gate", None)
        if not callable(gate_getter) or gate_getter() is not execution_gate:
            raise RuntimeWiringError("luna_gate facade does not reference the shared ExecutionGate")
        checks["luna_gate_facade_uses_shared_gate"] = True

    if event_bridge is not None:
        _require_same_instance(
            component_name="event_bridge",
            component=event_bridge,
            attribute="bus",
            expected=bus,
        )
        checks["event_bridge_uses_shared_bus"] = True

    if background_host is not None:
        _require_same_instance(
            component_name="background_host",
            component=background_host,
            attribute="bus",
            expected=bus,
        )
        _require_same_instance(
            component_name="background_host",
            component=background_host,
            attribute="permissions",
            expected=permissions,
        )
        approvals = getattr(background_host, "approvals", None)
        durable_runner = getattr(background_host, "durable", None)
        try:
            require_port(approvals, ApprovalInboxPort, "background_host.approvals")
            require_port(durable_runner, DurableRunnerPort, "background_host.durable")
        except TypeError as exc:
            raise RuntimeWiringError(str(exc)) from exc
        _require_same_instance(
            component_name="background_host.approvals",
            component=approvals,
            attribute="bus",
            expected=bus,
        )
        _require_same_instance(
            component_name="background_host.approvals",
            component=approvals,
            attribute="permissions",
            expected=permissions,
        )
        _require_same_instance(
            component_name="background_host.durable",
            component=durable_runner,
            attribute="bus",
            expected=bus,
        )
        checks["background_host_uses_shared_services"] = True
        checks["approval_inbox_uses_shared_services"] = True
        checks["durable_runner_uses_shared_bus"] = True

    if agent_runtime is not None:
        if background_host is None:
            raise RuntimeWiringError("agent_runtime requires the shared background_host")
        _require_same_instance(
            component_name="agent_runtime",
            component=agent_runtime,
            attribute="host",
            expected=background_host,
        )
        orchestrator = getattr(agent_runtime, "orchestrator", None)
        if orchestrator is None:
            raise RuntimeWiringError("agent_runtime.orchestrator is required")
        _require_same_instance(
            component_name="agent_runtime.orchestrator",
            component=orchestrator,
            attribute="bus",
            expected=bus,
        )
        _require_same_instance(
            component_name="agent_runtime.orchestrator",
            component=orchestrator,
            attribute="runner",
            expected=background_host.durable,
        )
        _require_same_instance(
            component_name="agent_runtime.orchestrator",
            component=orchestrator,
            attribute="approvals",
            expected=background_host.approvals,
        )
        if agent_lifecycle is not None:
            _require_same_instance(
                component_name="agent_runtime.orchestrator",
                component=orchestrator,
                attribute="lifecycle",
                expected=agent_lifecycle,
            )
        _require_same_instance(
            component_name="background_host",
            component=background_host,
            attribute="orchestrator",
            expected=orchestrator,
        )
        checks["agent_runtime_uses_shared_host_services"] = True

    if task_board is not None:
        _require_same_instance(
            component_name="task_board",
            component=task_board,
            attribute="bus",
            expected=bus,
        )
        checks["task_board_uses_shared_bus"] = True

    if registry is not None:
        try:
            require_port(registry, ServiceRegistryPort, "service_registry")
        except TypeError as exc:
            raise RuntimeWiringError(str(exc)) from exc
        checks["service_registry_port"] = True
        registered_ids = set(registry.ids())
        expected_registered_services = {
            "veio.event_bus": bus,
            "veio.permissions": permissions,
            "veio.execution_gate": execution_gate,
            "veio.logger": logger,
            "luna.model_router": provider_adapter,
            "luna.dialog_memory": context_adapter,
            "veio.settings": settings_adapter,
            "veio.configuration": configuration_adapter,
        }
        for module_id, expected_service in expected_registered_services.items():
            if expected_service is None:
                continue
            if module_id not in registered_ids:
                raise RuntimeWiringError(
                    f"service_registry is missing the shared owner {module_id}"
                )
            actual_service = registry.get(module_id)
            if actual_service is not expected_service:
                raise RuntimeWiringError(
                    f"service_registry.{module_id} is not the shared application instance"
                )
        checks["service_registry_uses_shared_instances"] = True

    if logger is not None:
        try:
            require_port(logger, StructuredLoggerPort, "structured_logger")
        except TypeError as exc:
            raise RuntimeWiringError(str(exc)) from exc
        checks["structured_logger_port"] = True

    if model_router is not None:
        try:
            require_port(model_router, ModelRouterPort, "model_router")
        except TypeError as exc:
            raise RuntimeWiringError(str(exc)) from exc
        checks["model_router_port"] = True

    if provider_adapter is not None:
        if model_router is None:
            raise RuntimeWiringError("provider_adapter requires the original model_router")
        try:
            require_port(provider_adapter, ModelRouterPort, "provider_adapter")
        except TypeError as exc:
            raise RuntimeWiringError(str(exc)) from exc
        _require_same_instance(
            component_name="provider_adapter",
            component=provider_adapter,
            attribute="router",
            expected=model_router,
        )
        checks["provider_adapter_wraps_original_router"] = True

    if context_adapter is not None:
        try:
            require_port(context_adapter, ContextMemoryPort, "context_adapter")
        except TypeError as exc:
            raise RuntimeWiringError(str(exc)) from exc
        if context_builder is None:
            raise RuntimeWiringError("context_adapter requires the original context_builder")
        _require_same_instance(
            component_name="context_adapter",
            component=context_adapter,
            attribute="builder",
            expected=context_builder,
        )
        checks["context_adapter_uses_original_builder"] = True

    if settings_adapter is not None:
        try:
            require_port(settings_adapter, SettingsPort, "settings_adapter")
        except TypeError as exc:
            raise RuntimeWiringError(str(exc)) from exc
        if settings_owner is None:
            raise RuntimeWiringError("settings_adapter requires the original settings_owner")
        _require_same_instance(
            component_name="settings_adapter",
            component=settings_adapter,
            attribute="owner",
            expected=settings_owner,
        )
        checks["settings_adapter_uses_original_owner"] = True

    if configuration_adapter is not None:
        try:
            require_port(configuration_adapter, ConfigurationPort, "configuration_adapter")
        except TypeError as exc:
            raise RuntimeWiringError(str(exc)) from exc
        checks["configuration_adapter_port"] = True

    if json_store is not None:
        try:
            require_port(json_store, JsonSnapshotStorePort, "json_snapshot_store")
        except TypeError as exc:
            raise RuntimeWiringError(str(exc)) from exc
        checks["json_snapshot_store_port"] = True

    if journals is not None:
        if not isinstance(journals, dict):
            raise RuntimeWiringError("journals must be a name-to-instance mapping")
        for name, journal in journals.items():
            journal_report = assert_integrity_journal_contract(journal, f"journal.{name}")
            checks[f"journal.{name}.integrity_port"] = journal_report["port_valid"]
            checks[f"journal.{name}.integrity_ok"] = journal_report["integrity_ok"]

    if tool_agent is not None:
        checks.update(assert_tool_agent_contract(tool_agent))

    return checks


__all__ = [
    "RuntimeWiringError",
    "assert_shared_runtime",
    "assert_integrity_journal_contract",
    "assert_tool_agent_contract",
]
