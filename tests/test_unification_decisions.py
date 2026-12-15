# -*- coding: utf-8 -*-
"""قرارات التوحيد الموثقة (الأنظمة 35، 37، 40، 48، 55، 56، 58).

يجمد قرارات التوحيد في سجل الأنظمة: كل نظام موحّد يبقى deprecated
بديلًا متوافقًا موثقًا، والنظام المستوعِب يجب أن يكون له تنفيذ موثق
فعلًا — وأي عودة أو تكرار مستقبلي يحتاج قرار مالك جديد موثق.
"""
from __future__ import annotations

import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
for candidate in (str(BASE), str(BASE / "modules")):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

import loky_system_registry as registry  # noqa: E402

# (رقم النظام الموحّد، معرّفه، رقم النظام المستوعِب، معرّفه)
DECISIONS = [
    (35, "digital_security_center", 6, "security_governance"),
    (37, "knowledge_universe", 22, "digital_second_brain"),
    (40, "digital_communication_hub", 21, "communication_manager"),
    (48, "knowledge_teaching", 8, "study_center"),
    (55, "knowledge_fusion", 22, "digital_second_brain"),
    (56, "personalization_core", 10, "evolution_personalization"),
    (58, "collaboration_engine", 3, "agent_orchestrator"),
]

_BY_ID = {item["id"]: item for item in registry.SYSTEMS}


def test_registry_holds_exactly_sixty_unique_systems():
    assert len(registry.SYSTEMS) == 60
    assert len(_BY_ID) == 60


def test_each_unification_decision_is_frozen_in_the_registry():
    for number, deprecated_id, absorbing_number, absorbing_id in DECISIONS:
        deprecated = _BY_ID[deprecated_id]
        assert deprecated["number"] == number
        assert deprecated["implementation_state"] == "deprecated", deprecated_id
        assert deprecated["runtime_connected"] is False

        absorbing = _BY_ID[absorbing_id]
        assert absorbing["number"] == absorbing_number
        assert absorbing["implementation_state"] in {
            "partial",
            "implemented_needs_device_test",
            "needs_setup",
            "verified_complete",
        }, absorbing_id


def test_personal_coach_never_works_without_life_os():
    working = {"partial", "implemented_needs_device_test", "needs_setup", "verified_complete"}
    coach = _BY_ID["personal_coach"]
    life_os = _BY_ID["life_os"]
    if coach["implementation_state"] in working:
        assert life_os["implementation_state"] in working, "المدرّب لا يعمل بدون حياة OS"


def test_smart_home_systems_are_never_marked_working():
    for system_id in ("smart_home", "smart_environment"):
        assert _BY_ID[system_id]["implementation_state"] != "verified_complete"
        assert _BY_ID[system_id]["runtime_connected"] is False
