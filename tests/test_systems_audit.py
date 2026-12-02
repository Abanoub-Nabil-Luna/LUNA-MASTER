# -*- coding: utf-8 -*-
"""حراسة تدقيق الأنظمة الستين: 60 سجلًا، حالات من المفردات المسموحة،
وأدلة موجودة فعلًا على القرص، ومزامنة كاملة مع الكتالوج وسجل التشغيل."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
AUDIT = BASE / "data/catalogs/LOKY_SYSTEMS_60_AUDIT_AR.json"
CATALOG = BASE / "data/catalogs/LOKY_SYSTEMS_60_CATALOG_AR.json"
SYNC = BASE / "tools/sync_systems_states.py"

ALLOWED_STATES = {
    "verified_complete",
    "implemented_needs_device_test",
    "partial",
    "needs_setup",
    "specification_only",
    "blocked",
    "deprecated",
}


def _audit():
    return json.loads(AUDIT.read_text(encoding="utf-8"))


def test_audit_has_sixty_unique_systems_matching_catalog():
    audit = _audit()
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    assert len(audit["systems"]) == 60
    assert len({s["id"] for s in audit["systems"]}) == 60
    assert {s["id"] for s in audit["systems"]} == {s["id"] for s in catalog["systems"]}
    assert [s["number"] for s in audit["systems"]] == list(range(1, 61))


def test_all_states_from_allowed_vocabulary():
    for s in _audit()["systems"]:
        assert s["implementation_state"] in ALLOWED_STATES, s["id"]
        assert isinstance(s["runtime_connected"], bool)
        assert isinstance(s["verified"], bool)


def test_every_non_specification_state_has_existing_evidence_files():
    for s in _audit()["systems"]:
        if s["implementation_state"] == "specification_only":
            continue
        assert s["evidence"]["code_files"], f"{s['id']}: missing code evidence"
        for rel in s["evidence"]["code_files"] + s["evidence"]["test_files"]:
            assert (BASE / rel).is_file(), f"{s['id']}: evidence missing: {rel}"


def test_no_upgraded_system_lacks_tests():
    for s in _audit()["systems"]:
        if s["implementation_state"] != "specification_only":
            assert s["evidence"]["test_files"], f"{s['id']}: upgraded without tests"


def test_catalog_and_registry_are_synced_with_audit():
    result = subprocess.run(
        [sys.executable, str(SYNC)],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr
    audit = {s["id"]: s for s in _audit()["systems"]}
    catalog = {s["id"]: s for s in json.loads(CATALOG.read_text(encoding="utf-8"))["systems"]}
    for sid, expected in audit.items():
        for field in ("implementation_state", "runtime_connected", "verified"):
            assert catalog[sid][field] == expected[field], f"{sid}.{field}"
