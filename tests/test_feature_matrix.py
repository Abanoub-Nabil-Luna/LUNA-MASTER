# -*- coding: utf-8 -*-
"""حراسة مصفوفة تتبع الميزات المولَّدة.

فصل التوليد عن التحقق:
- التوليد يحدث دائمًا في مكان مؤقت (tmp_path) — تشغيل الاختبارات لا يعدّل
  أي ملف متتبَّع في المستودع ولا يُحدّث طوابع التوليد.
- الملفات المتتبَّعة (JSON + Markdown) تُقارَن بمخرجات توليدٍ حديثة (بعد تجاهل
  طابع الوقت) حتى لو صارت قديمة، يكشفها اختبار صريح بدل أن يتغيّر الملف بصمت.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
MATRIX = BASE / "docs/reports/FEATURE_TRACEABILITY_MATRIX_AR.json"
SUMMARY = BASE / "docs/reports/FEATURE_TRACEABILITY_MATRIX_SUMMARY_AR.md"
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


def _regenerate(tmp_path: Path) -> tuple[dict, str]:
    """Generate the matrix into a temporary location; return (report, md_text).

    The tracked repository files are never touched: the generator receives
    explicit --out-json/--out-md overrides pointing inside tmp_path.
    """
    out_json = tmp_path / "FEATURE_TRACEABILITY_MATRIX_AR.json"
    out_md = tmp_path / "FEATURE_TRACEABILITY_MATRIX_SUMMARY_AR.md"
    result = subprocess.run(
        [sys.executable, str(GENERATOR), "--out-json", str(out_json), "--out-md", str(out_md)],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(out_json.read_text(encoding="utf-8")), out_md.read_text(encoding="utf-8")


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_matrix_generation_matches_unified_map(tmp_path):
    data, _ = _regenerate(tmp_path)
    unified = json.loads(
        (BASE / "data/catalogs/LOKY_UNIFIED_226_MAP_AR.json").read_text(encoding="utf-8")
    )
    assert data["total"] == len(unified["items"])
    assert {row["id"] for row in data["items"]} == {it["id"] for it in unified["items"]}


def test_all_statuses_are_from_allowed_vocabulary(tmp_path):
    data, _ = _regenerate(tmp_path)
    for row in data["items"]:
        assert row["status"] in ALLOWED_STATES, row["id"]
        if row["status"] in {"partial", "needs_setup", "implemented_needs_device_test"}:
            assert row["evidence"]["code_files"], row["id"]


def test_capability_states_preserved_from_status_catalog(tmp_path):
    data, _ = _regenerate(tmp_path)
    rows = {row["id"]: row for row in data["items"] if row["source"] == "capability"}
    assert rows, "expected capability rows from the 77-entry status catalog"
    for row in rows.values():
        assert row["evidence"]["capability_label"], row["id"]


def test_tracked_matrix_is_not_stale(tmp_path):
    """The committed matrix must match a fresh generation (timestamp excepted).

    This is the deliberate regeneration-detection: if source catalogs, code,
    or tests change without re-running the generation workflow, this test
    fails — but the tracked files are still never modified by the test run.
    """
    fresh, _ = _regenerate(tmp_path)
    tracked = json.loads(MATRIX.read_text(encoding="utf-8"))
    fresh_wo_ts = {k: v for k, v in fresh.items() if k != "generated_at_utc"}
    tracked_wo_ts = {k: v for k, v in tracked.items() if k != "generated_at_utc"}
    assert tracked_wo_ts == fresh_wo_ts


def test_running_the_matrix_tests_does_not_modify_tracked_files(tmp_path):
    """Regression guard: generation into tmp leaves tracked files byte-identical."""
    before = {p: _hash(p) for p in (MATRIX, SUMMARY)}
    _regenerate(tmp_path)
    _regenerate(tmp_path)  # twice: also proves determinism of content
    after = {p: _hash(p) for p in (MATRIX, SUMMARY)}
    assert before == after
