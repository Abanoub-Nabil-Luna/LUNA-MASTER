# -*- coding: utf-8 -*-
"""Acceptance tests for VEIO shared foundation interfaces and their real owners."""
from __future__ import annotations

import json
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

from modules.core.core_foundation.veio_tool_registry import ToolRegistry
from modules.core.core_foundation.veio_session_event_store import SessionEventStore
from modules.core.agents.agent_task_lifecycle import AgentTaskLifecycle
from modules.core.agents.veio_agent_execution_runtime import AgentExecutionRuntime
from modules.core.features.veio_task_board import TaskBoard
from modules.foundation.events import EventBus
from modules.foundation.permissions import PermissionManager
from modules.host.veio_background_host import BackgroundHost
from modules.integration import AppFoundation, ExecutionGate, SettingsAdapter
from modules.integration.runtime_contract import (
    RuntimeWiringError,
    assert_integrity_journal_contract,
    assert_shared_runtime,
    assert_tool_agent_contract,
)


class StubRouter:
    provider = "stub"

    def complete(self, messages, **kwargs):
        return {"ok": True}

    def status(self):
        return {"provider": self.provider}

    def is_ready(self, purpose=None):
        return True


class StubSettingsOwner:
    def __init__(self, path: Path):
        self.state_path = path
        self.state = {"privacy_mode": "normal", "autonomy_level": "approval_required"}
        self._lock = threading.RLock()
        self.saves = 0

    def _save(self):
        with self._lock:
            self.state_path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.state_path.with_suffix(".tmp")
            temporary.write_text(json.dumps(self.state, ensure_ascii=False), encoding="utf-8")
            temporary.replace(self.state_path)
            self.saves += 1


def test_app_foundation_registers_original_router_context_and_settings_owners(tmp_path):
    router = StubRouter()
    owner = StubSettingsOwner(tmp_path / "lok_data" / "partial_features.json")
    context_builder = lambda messages, query="", **kwargs: messages
    foundation = AppFoundation()
    try:
        foundation.initialize(
            model_router=router,
            context_memory_fn=context_builder,
            settings_owner=owner,
        )
        provider = foundation.service("luna.model_router")
        context = foundation.service("luna.dialog_memory")
        settings = foundation.service("veio.settings")
        configuration = foundation.service("veio.configuration")
        assert provider.router is router
        assert provider.provider == "stub"
        assert context.build([{"role": "user", "content": "hello"}]) == [
            {"role": "user", "content": "hello"}
        ]
        assert settings.owner is owner
        assert settings.get("privacy_mode") == "normal"
        assert foundation.settings is settings
        assert_shared_runtime(
            bus=foundation.bus,
            permissions=foundation.permissions,
            registry=foundation.registry,
            model_router=router,
            provider_adapter=provider,
            context_adapter=context,
            context_builder=context_builder,
        )
        clean, errors = configuration.validate(
            {"theme": {"type": "str", "default": "dark"}},
            {"theme": "violet"},
        )
        assert clean == {"theme": "violet"}
        assert errors == []
        assert foundation.configuration is configuration
    finally:
        foundation.shutdown()


def test_settings_adapter_reads_a_copy_and_persists_through_the_existing_owner(tmp_path):
    owner = StubSettingsOwner(tmp_path / "partial_features.json")
    adapter = SettingsAdapter(owner)

    snapshot = adapter.snapshot()
    snapshot["privacy_mode"] = "private"
    assert owner.state["privacy_mode"] == "normal"

    adapter.set("privacy_mode", "private")
    assert owner.state["privacy_mode"] == "private"
    assert json.loads(owner.state_path.read_text(encoding="utf-8"))["privacy_mode"] == "private"
    assert owner.saves == 1


def test_settings_adapter_rejects_non_finite_and_oversized_values(tmp_path):
    adapter = SettingsAdapter(StubSettingsOwner(tmp_path / "settings.json"))
    with pytest.raises(ValueError):
        adapter.set("bad", float("nan"))
    with pytest.raises(ValueError):
        adapter.set("bad", "x" * (1_048_577))


def test_runtime_contract_validates_real_service_ports_and_identity(tmp_path):
    router = StubRouter()
    settings_owner = StubSettingsOwner(tmp_path / "partial_features.json")
    foundation = AppFoundation()
    try:
        foundation.initialize(
            model_router=router,
            settings_owner=settings_owner,
            context_memory_fn=lambda messages, query="", **kwargs: messages,
        )
        gate = foundation.create_execution_gate()
        from modules.core.core_foundation.loky_foundation import AtomicJSONStore

        store = AtomicJSONStore(tmp_path / "unified-memory.json", {"version": 1, "items": []})
        result = assert_shared_runtime(
            bus=foundation.bus,
            permissions=foundation.permissions,
            execution_gate=gate,
            registry=foundation.registry,
            logger=foundation.logger,
            model_router=router,
            provider_adapter=foundation.service("luna.model_router"),
            settings_adapter=foundation.settings,
            settings_owner=settings_owner,
            configuration_adapter=foundation.configuration,
            json_store=store,
        )
        assert result["execution_gate_uses_shared_permissions"] is True
        assert result["provider_adapter_wraps_original_router"] is True
        assert result["settings_adapter_uses_original_owner"] is True
        assert result["json_snapshot_store_port"] is True
        assert result["service_registry_port"] is True
        assert result["structured_logger_port"] is True
        assert result["configuration_adapter_port"] is True
        assert result["service_registry_uses_shared_instances"] is True
    finally:
        foundation.shutdown()


def test_contract_rejects_a_provider_adapter_wrapping_another_router(tmp_path):
    foundation = AppFoundation()
    owner = StubSettingsOwner(tmp_path / "settings.json")
    first, second = StubRouter(), StubRouter()
    try:
        foundation.initialize(model_router=first, settings_owner=owner)
        wrong_adapter = SimpleNamespace(
            router=second,
            provider="stub",
            complete=lambda *args, **kwargs: None,
            status=lambda: {},
            is_ready=lambda *args, **kwargs: True,
        )
        with pytest.raises(RuntimeWiringError, match="provider_adapter.router"):
            assert_shared_runtime(
                bus=foundation.bus,
                permissions=foundation.permissions,
                model_router=first,
                provider_adapter=wrong_adapter,
            )
    finally:
        foundation.shutdown()


def test_contract_rejects_a_settings_adapter_wrapping_a_different_owner(tmp_path):
    first = StubSettingsOwner(tmp_path / "one.json")
    second = StubSettingsOwner(tmp_path / "two.json")
    adapter = SettingsAdapter(second)
    foundation = AppFoundation()
    try:
        foundation.initialize(settings_owner=first)
        with pytest.raises(RuntimeWiringError, match="settings_adapter.owner"):
            assert_shared_runtime(
                bus=foundation.bus,
                permissions=foundation.permissions,
                settings_adapter=adapter,
                settings_owner=first,
            )
    finally:
        foundation.shutdown()


def test_background_host_and_task_board_share_app_foundation_instances(tmp_path):
    foundation = AppFoundation()
    host = BackgroundHost(
        store_dir=tmp_path / "background",
        bus=foundation.bus,
        permissions=foundation.permissions,
    )
    board = TaskBoard(host.bus, store_path=tmp_path / "task-board.json")
    try:
        result = assert_shared_runtime(
            bus=foundation.bus,
            permissions=foundation.permissions,
            execution_gate=foundation.create_execution_gate(),
            background_host=host,
            task_board=board,
        )
        assert result["background_host_uses_shared_services"] is True
        assert result["task_board_uses_shared_bus"] is True
    finally:
        board.close()
        host.stop(timeout=0.1)
        foundation.shutdown()


def test_contract_rejects_independent_gate_background_host_and_task_board_bus(tmp_path):
    foundation = AppFoundation()
    foreign_gate = ExecutionGate(PermissionManager())
    private_host = BackgroundHost(
        store_dir=tmp_path / "private",
        bus=EventBus(),
        permissions=PermissionManager(),
    )
    private_board = TaskBoard(EventBus(), store_path=tmp_path / "board.json")
    try:
        with pytest.raises(RuntimeWiringError, match="execution_gate.permissions"):
            assert_shared_runtime(
                bus=foundation.bus,
                permissions=foundation.permissions,
                execution_gate=foreign_gate,
            )
        with pytest.raises(RuntimeWiringError, match="background_host.bus"):
            assert_shared_runtime(
                bus=foundation.bus,
                permissions=foundation.permissions,
                background_host=private_host,
            )
        with pytest.raises(RuntimeWiringError, match="task_board.bus"):
            assert_shared_runtime(
                bus=foundation.bus,
                permissions=foundation.permissions,
                task_board=private_board,
            )
    finally:
        private_host.stop(timeout=0.1)
        private_board.close()
        foundation.shutdown()


def test_tool_agent_registry_is_the_authoritative_tool_mapping():
    registry = ToolRegistry.from_legacy([SimpleNamespace(
        name="search",
        description="search",
        fn=lambda args: "ok",
        params={},
        risk="read",
    )])
    agent = SimpleNamespace(
        tool_registry=registry,
        tool_scope=ToolRegistry.ROOT,
        tools=registry.as_legacy_map(ToolRegistry.ROOT),
    )
    assert assert_tool_agent_contract(agent)["tool_agent_uses_its_scoped_registry"] is True

    agent.tools = {"search": object()}
    with pytest.raises(RuntimeWiringError, match="diverged"):
        assert_tool_agent_contract(agent)



def test_configuration_adapter_loads_only_schema_validated_values(tmp_path):
    foundation = AppFoundation()
    config_file = tmp_path / "veio-config.json"
    config_file.write_text(
        json.dumps({"theme": "violet", "unexpected": "no"}),
        encoding="utf-8",
    )
    try:
        foundation.initialize()
        adapter = foundation.service("veio.configuration")
        clean, errors = adapter.load(
            config_file,
            {"theme": {"type": "str", "default": "dark"}},
        )
        assert clean == {"theme": "violet"}
        assert any("unexpected key" in error for error in errors)
    finally:
        foundation.shutdown()


def test_integrity_journal_contracts_cover_real_chat_and_agent_sqlite_stores(tmp_path):
    chat = SessionEventStore(tmp_path / "chat.sqlite3")
    lifecycle = AgentTaskLifecycle(
        store_path=tmp_path / "agent-lifecycle.sqlite3"
    )
    foundation = AppFoundation()
    try:
        lifecycle.begin("tools")
        report = assert_shared_runtime(
            bus=foundation.bus,
            permissions=foundation.permissions,
            journals={
                "chat_session": chat,
                "agent_task_lifecycle": lifecycle,
            },
        )
        assert report["journal.chat_session.integrity_port"] is True
        assert report["journal.chat_session.integrity_ok"] is True
        assert report["journal.agent_task_lifecycle.integrity_port"] is True
        assert report["journal.agent_task_lifecycle.integrity_ok"] is True
    finally:
        chat.close()
        lifecycle.close()
        foundation.shutdown()


def test_integrity_failure_is_reported_without_becoming_a_port_failure():
    class UnhealthyJournal:
        def integrity_report(self):
            return {"ok": False, "events": 3}

        def close(self):
            return None

    report = assert_integrity_journal_contract(UnhealthyJournal(), "unhealthy")
    assert report["port_valid"] is True
    assert report["integrity_report_available"] is True
    assert report["integrity_ok"] is False



def test_gate_facade_must_reference_the_application_execution_gate():
    foundation = AppFoundation()
    gate = foundation.create_execution_gate()
    facade = SimpleNamespace(gate=lambda: gate)
    try:
        result = assert_shared_runtime(
            bus=foundation.bus,
            permissions=foundation.permissions,
            execution_gate=gate,
            gate_facade=facade,
        )
        assert result["luna_gate_facade_uses_shared_gate"] is True
        with pytest.raises(RuntimeWiringError, match="luna_gate facade"):
            assert_shared_runtime(
                bus=foundation.bus,
                permissions=foundation.permissions,
                execution_gate=gate,
                gate_facade=SimpleNamespace(gate=lambda: ExecutionGate(PermissionManager())),
            )
    finally:
        foundation.shutdown()


def test_agent_execution_runtime_reuses_host_runner_bus_approvals_and_lifecycle(tmp_path):
    foundation = AppFoundation()
    host = BackgroundHost(
        store_dir=tmp_path / "background",
        bus=foundation.bus,
        permissions=foundation.permissions,
    )
    lifecycle = AgentTaskLifecycle(store_path=tmp_path / "agent-lifecycle.sqlite3")
    try:
        runtime = AgentExecutionRuntime(
            host=host,
            lifecycle=lifecycle,
            store_dir=tmp_path / "agent-runtime",
            executor=lambda step: "verified",
        )
        report = assert_shared_runtime(
            bus=foundation.bus,
            permissions=foundation.permissions,
            background_host=host,
            agent_runtime=runtime,
            agent_lifecycle=lifecycle,
        )
        assert report["agent_runtime_uses_shared_host_services"] is True
    finally:
        host.stop(timeout=0.1)
        lifecycle.close()
        foundation.shutdown()


def test_settings_adapter_restores_in_memory_value_when_persistence_fails(tmp_path):
    owner = StubSettingsOwner(tmp_path / "partial_features.json")
    adapter = SettingsAdapter(owner)

    def fail_save():
        raise OSError("disk full")

    owner._save = fail_save
    with pytest.raises(OSError, match="disk full"):
        adapter.set("privacy_mode", "private")
    assert owner.state["privacy_mode"] == "normal"



def test_app_foundation_owns_one_execution_gate_and_registers_the_same_instance():
    foundation = AppFoundation()
    router = StubRouter()
    try:
        foundation.initialize(model_router=router)
        first = foundation.create_execution_gate()
        second = foundation.create_execution_gate()
        assert first is second
        assert first.permissions is foundation.permissions
        assert foundation.service("veio.execution_gate") is first
        report = assert_shared_runtime(
            bus=foundation.bus,
            permissions=foundation.permissions,
            execution_gate=first,
            registry=foundation.registry,
        )
        assert report["service_registry_uses_shared_instances"] is True
    finally:
        foundation.shutdown()


def test_runtime_contract_rejects_event_bridge_with_private_bus():
    foundation = AppFoundation()
    try:
        with pytest.raises(RuntimeWiringError, match="event_bridge.bus"):
            assert_shared_runtime(
                bus=foundation.bus,
                permissions=foundation.permissions,
                event_bridge=SimpleNamespace(bus=EventBus()),
            )
    finally:
        foundation.shutdown()



def test_runtime_contract_rejects_context_adapter_wrapping_another_builder(tmp_path):
    foundation = AppFoundation()
    original = lambda messages, query="", **kwargs: messages
    replacement = lambda messages, query="", **kwargs: []
    try:
        foundation.initialize(model_router=StubRouter(), context_memory_fn=original)
        with pytest.raises(RuntimeWiringError, match="context_adapter.builder"):
            assert_shared_runtime(
                bus=foundation.bus,
                permissions=foundation.permissions,
                registry=foundation.registry,
                provider_adapter=foundation.service("luna.model_router"),
                model_router=foundation.service("luna.model_router").router,
                context_adapter=foundation.service("luna.dialog_memory"),
                context_builder=replacement,
            )
    finally:
        foundation.shutdown()


def test_approval_inbox_and_durable_runner_are_bound_to_same_host_owners(tmp_path):
    foundation = AppFoundation()
    host = BackgroundHost(
        store_dir=tmp_path / "background",
        bus=foundation.bus,
        permissions=foundation.permissions,
    )
    try:
        assert host.approvals.bus is foundation.bus
        assert host.approvals.permissions is foundation.permissions
        assert host.durable.bus is foundation.bus
        report = assert_shared_runtime(
            bus=foundation.bus,
            permissions=foundation.permissions,
            background_host=host,
        )
        assert report["approval_inbox_uses_shared_services"] is True
        assert report["durable_runner_uses_shared_bus"] is True
    finally:
        host.stop(timeout=0.1)
        foundation.shutdown()
