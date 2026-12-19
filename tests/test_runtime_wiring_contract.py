# -*- coding: utf-8 -*-
"""Regression tests for shared application service ownership (Phase 1)."""
from __future__ import annotations

import pytest

from modules.core.features.veio_task_board import TaskBoard
from modules.foundation.events import EventBus
from modules.foundation.permissions import PermissionManager
from modules.host.veio_background_host import BackgroundHost
from modules.integration import AppFoundation, ExecutionGate
from modules.integration.runtime_contract import (
    RuntimeWiringError,
    assert_shared_runtime,
)


def test_app_foundation_creates_gate_with_its_authoritative_permission_manager():
    foundation = AppFoundation()
    try:
        gate = foundation.create_execution_gate()
        assert gate.permissions is foundation.permissions
        report = assert_shared_runtime(
            bus=foundation.bus,
            permissions=foundation.permissions,
            execution_gate=gate,
        )
        assert report["execution_gate_uses_shared_permissions"] is True
    finally:
        foundation.shutdown()


def test_runtime_contract_rejects_an_independent_permission_manager():
    foundation = AppFoundation()
    foreign_gate = ExecutionGate(PermissionManager())
    try:
        with pytest.raises(RuntimeWiringError, match="execution_gate.permissions"):
            assert_shared_runtime(
                bus=foundation.bus,
                permissions=foundation.permissions,
                execution_gate=foreign_gate,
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
    board = TaskBoard(
        host.bus,
        store_path=tmp_path / "task-board.json",
    )
    try:
        report = assert_shared_runtime(
            bus=foundation.bus,
            permissions=foundation.permissions,
            execution_gate=foundation.create_execution_gate(),
            background_host=host,
            task_board=board,
        )
        assert report["background_host_uses_shared_services"] is True
        assert report["task_board_uses_shared_bus"] is True
    finally:
        board.close()
        host.stop(timeout=0.1)
        foundation.shutdown()


def test_runtime_contract_rejects_a_background_host_with_private_services(tmp_path):
    foundation = AppFoundation()
    private_host = BackgroundHost(
        store_dir=tmp_path / "private-background",
        bus=EventBus(),
        permissions=PermissionManager(),
    )
    try:
        with pytest.raises(RuntimeWiringError, match="background_host.bus"):
            assert_shared_runtime(
                bus=foundation.bus,
                permissions=foundation.permissions,
                execution_gate=foundation.create_execution_gate(),
                background_host=private_host,
            )
    finally:
        private_host.stop(timeout=0.1)
        foundation.shutdown()


def test_runtime_contract_rejects_a_task_board_on_a_different_bus(tmp_path):
    foundation = AppFoundation()
    private_board_bus = EventBus()
    board = TaskBoard(private_board_bus, store_path=tmp_path / "private-board.json")
    try:
        with pytest.raises(RuntimeWiringError, match="task_board.bus"):
            assert_shared_runtime(
                bus=foundation.bus,
                permissions=foundation.permissions,
                task_board=board,
            )
    finally:
        board.close()
        foundation.shutdown()
