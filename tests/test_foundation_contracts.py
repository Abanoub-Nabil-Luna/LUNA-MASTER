# -*- coding: utf-8 -*-
"""حارسة عقود الأساس: ModuleManifest + ServiceRegistry + validate."""
from __future__ import annotations

import pytest

from modules.foundation.contracts import (
    CONTRACT_ONLY, IMPLEMENTED, SAMPLE, IMPLEMENTATION_STATUSES, INTERFACE_ROLES,
    ModuleManifest, ManifestError, require_valid_manifest, validate_manifest,
)
from modules.foundation.registry import (
    DEGRADED, FAILED, HEALTHY, RegistryError, ServiceRegistry,
)


def _manifest(**overrides) -> ModuleManifest:
    base = dict(
        id='test.sample', name='Sample', version='0.1.0',
        interface_role='utility', implementation_status=SAMPLE,
    )
    base.update(overrides)
    return ModuleManifest(**base)


# --- validate_manifest -------------------------------------------------------

def test_valid_manifest_passes():
    assert validate_manifest(_manifest()) == []


def test_invalid_id_is_rejected():
    errors = validate_manifest(_manifest(id='bad id!'))
    assert any('invalid module id' in e for e in errors)


def test_unknown_role_and_status_rejected():
    errors = validate_manifest(_manifest(interface_role='warp_drive'))
    assert any('interface_role' in e for e in errors)
    errors = validate_manifest(_manifest(implementation_status='MAGIC'))
    assert any('implementation_status' in e for e in errors)


def test_implemented_requires_test_evidence():
    errors = validate_manifest(_manifest(implementation_status=IMPLEMENTED))
    assert any('test_evidence' in e for e in errors)


def test_contract_only_may_not_require_python_dependencies():
    errors = validate_manifest(_manifest(
        implementation_status=CONTRACT_ONLY, python_dependencies=('somepkg',)))
    assert any('CONTRACT_ONLY' in e for e in errors)


def test_unknown_permissions_rejected():
    errors = validate_manifest(_manifest(permissions=('root',)))
    assert any('permission' in e for e in errors)


def test_require_valid_manifest_raises():
    with pytest.raises(ManifestError):
        require_valid_manifest(_manifest(id=''))


def test_interface_roles_cover_the_target_layers():
    for role in ('ai_provider', 'voice_engine', 'memory_engine', 'browser_automation',
                 'computer_control', 'research_engine', 'task_agent', 'workspace_connector'):
        assert role in INTERFACE_ROLES


# --- ServiceRegistry ---------------------------------------------------------

def test_register_and_discover_by_role():
    reg = ServiceRegistry()
    reg.register(_manifest(id='a.one', interface_role='ai_provider'))
    reg.register(_manifest(id='b.two', interface_role='memory_engine'))
    assert reg.by_role('ai_provider') == ['a.one']
    assert 'a.one' in reg.ids()


def test_duplicate_registration_rejected():
    reg = ServiceRegistry()
    reg.register(_manifest())
    with pytest.raises(RegistryError):
        reg.register(_manifest())


def test_lazy_initialization_and_health():
    reg = ServiceRegistry()
    reg.register(_manifest(id='svc.ok'), factory=lambda: {'ready': True})
    assert reg.health('svc.ok') == 'unknown'
    assert reg.get('svc.ok') == {'ready': True}
    assert reg.health('svc.ok') == HEALTHY


def test_factory_failure_is_isolated():
    def boom():
        raise RuntimeError('nope')
    reg = ServiceRegistry()
    reg.register(_manifest(id='svc.bad'), factory=boom)
    with pytest.raises(RuntimeError):
        reg.get('svc.bad')
    assert reg.health('svc.bad') == FAILED


def test_contract_only_module_is_degraded_not_crashing():
    reg = ServiceRegistry()
    reg.register(_manifest(id='svc.contract', implementation_status=CONTRACT_ONLY))
    with pytest.raises(RegistryError):
        reg.get('svc.contract')
    assert reg.health('svc.contract') == DEGRADED


def test_dependency_order_is_topological():
    order_seen = []
    reg = ServiceRegistry()
    reg.register(_manifest(id='dep.db'), factory=lambda: order_seen.append('db') or object())
    reg.register(_manifest(id='app.mem', dependencies=('dep.db',)),
                 factory=lambda: order_seen.append('mem') or object())
    report = reg.initialize_all()
    assert report['dep.db'] == HEALTHY and report['app.mem'] == HEALTHY
    assert order_seen == ['db', 'mem']


def test_cyclic_dependency_detected():
    reg = ServiceRegistry()
    reg.register(_manifest(id='x.a', dependencies=('x.b',)))
    reg.register(_manifest(id='x.b', dependencies=('x.a',)))
    with pytest.raises(RegistryError, match='cyclic'):
        reg.initialize_all()


def test_missing_dependency_detected():
    reg = ServiceRegistry()
    reg.register(_manifest(id='lonely', dependencies=('ghost',)))
    with pytest.raises(RegistryError, match='missing dependency'):
        reg.initialize_all()


def test_stop_all_calls_close_in_reverse_order():
    closed = []
    reg = ServiceRegistry()
    reg.register(_manifest(id='s.first'), factory=lambda: type('S1', (), {'close': staticmethod(lambda: closed.append(1))})())
    reg.register(_manifest(id='s.second'), factory=lambda: type('S2', (), {'close': staticmethod(lambda: closed.append(2))})())
    reg.initialize_all()
    reg.stop_all()
    assert closed == [2, 1]
    assert reg.health('s.first') == 'unknown'
