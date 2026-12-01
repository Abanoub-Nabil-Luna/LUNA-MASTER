# -*- coding: utf-8 -*-
"""حراسة مصفوفة تتبع الميزات المولدة."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
MATRIX = BASE / "docs/reports/FEATURE_TRACEABILITY_MATRIX_AR.json"
GENERATOR = BASE / "tools/build_feature_matrix.py"

ALLOWED_STATES = {
    "verified_complete",
    "implemented_needs_device_test",
    "partial",
    "needs_setup",
    "specification_only",
    "blocked",
    "deprecated",
}


def _regenerate():
    result = subprocess.run(
        [sys.executable, str(GENERATOR)],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr


def test_matrix_exists_and_matches_unified_map():
    _regenerate()
    data = json.loads(MATRIX.read_text(encoding="utf-8"))
    unified = json.loads(
        (BASE / "data/catalogs/LOKY_UNIFIED_226_MAP_AR.json").read_text(encoding="utf-8")
    )
    assert data["total"] == len(unified["items"])
    assert {row["id"] for row in data["items"]} == {it["id"] for it in unified["items"]}


def test_all_statuses_are_from_allowed_vocabulary():
    data = json.loads(MATRIX.read_text(encoding="utf-8"))
    for row in data["items"]:
        assert row["status"] in ALLOWED_STATES, row["id"]
        if row["status"] in {"partial", "needs_setup", "implemented_needs_device_test"}:
            assert row["evidence"]["code_files"], row["id"]


def test_capability_states_preserved_from_status_catalog():
    data = json.loads(MATRIX.read_text(encoding="utf-8"))
    rows = {row["id"]: row for row in data["items"] if row["source"] == "capability"}
    assert rows, "expected capability rows from the 77-entry status catalog"
    for row in rows.values():
        assert row["evidence"]["capability_label"], row["id"]
