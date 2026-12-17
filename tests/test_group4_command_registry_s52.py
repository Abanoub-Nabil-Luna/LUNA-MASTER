# -*- coding: utf-8 -*-
"""اختبارات تغطية نظام #52: أوامر مركز القيادة (المجموعة الرابعة) في السجل الموحد.

يثبت أن كل أوامر المجموعة الرابعة مسجلة كأدوات موحدة قابلة للاكتشاف
في ToolRegistry، وأن مسار التنفيذ الإلزامي واحد: سجل ← مخطط ← بوابة
موافقات لأدوات الكتابة. التنفيذ نفسه موجود في loky_group4.py (نظام #52)؛
هذا الملف يثبت التغطية عبر نقاط الدخول دون ادعاء إصلاح جديد.

الاختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "modules" / "core"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from modules.core.core_foundation.veio_tool_registry import (  # noqa: E402
    ToolRegistry,
    ToolRegistryError,
)
from modules.core.features.loky_group4 import (  # noqa: E402
    COMMAND_CENTER_TOOL_SPECS,
    GroupFourServices,
)


class _ApprovalGate:
    """بوابة موافقات وهمية بواجهة require فقط — نفس عقد الاستخدام."""

    def __init__(self):
        self.requests = []

    def require(self, name, reason):
        self.requests.append((name, reason))
        return {'approved': True, 'tool': name}


@pytest.fixture()
def services(tmp_path):
    return GroupFourServices(tmp_path)


def test_every_command_center_method_has_a_spec(services):
    """كل أداة في المواصفات تقابل دالة حقيقية على الخدمة — لا مواصفات يتيمة."""
    for spec in COMMAND_CENTER_TOOL_SPECS:
        method = getattr(services, spec['method'], None)
        assert callable(method), spec["method"]
    assert len(COMMAND_CENTER_TOOL_SPECS) == 10


def test_registration_covers_all_specs_in_group4_scope(services):
    registry = ToolRegistry()
    registered = services.register_command_center_tools(registry, scope='group4')
    expected = sorted(spec["name"] for spec in COMMAND_CENTER_TOOL_SPECS)
    assert registered == expected
    assert len(registry.get_all('group4')) == len(COMMAND_CENTER_TOOL_SPECS)
    for definition in registry.get_all("group4"):
        assert definition.owner == 'group4'
        assert definition.description.strip() != ''


def test_read_tool_executes_without_gate(services):
    outcome = services.command_center_dispatch('group4.command_center_status', {})
    assert outcome['risk'] == 'read'
    assert outcome['approval'] is None
    assert outcome['result']['group4_features'], 'حالة المركز تعرض صفوف الميزات'


def test_write_tool_refuses_without_gate(services):
    with pytest.raises(RuntimeError):
        services.command_center_dispatch('group4.add_event_rule',
                                        {'name': 'ق1', 'event': 'file.created', 'action': 'notify'})


def test_write_tool_executes_only_through_gate(services):
    gate = _ApprovalGate()
    outcome = services.command_center_dispatch('group4.add_event_rule',
                                              {'name': 'ق1', 'event': 'file.created',
                                               'action': 'notify', 'enabled': True},
                                              gate=gate)
    assert outcome['risk'] == 'write'
    assert outcome['approval'] == {'approved': True, 'tool': 'group4.add_event_rule'}
    assert gate.requests and gate.requests[0][0] == 'group4.add_event_rule'
    assert outcome['result']['execution'] == 'manual_review_only'


def test_unregistered_name_rejected(services):
    with pytest.raises(ValueError):
        services.command_center_dispatch('group4.not_a_command', {})


def test_schema_violation_rejected_before_gate(services):
    """diagnose يتطلب text — غيابه يرفض في المخطط قبل أي بوابة أو تنفيذ."""
    with pytest.raises(ToolRegistryError):
        services.command_center_dispatch('group4.diagnose', {})


def test_disabled_group4_blocks_dispatch(services):
    services.set_group_enabled(False)
    with pytest.raises(RuntimeError):
        services.command_center_dispatch('group4.command_center_status', {})