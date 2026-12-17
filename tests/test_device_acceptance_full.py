# -*- coding: utf-8 -*-
"""اختبارات قبول الجهاز الشامل — offscreen بالكامل بموديولات مؤقتة."""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "device_acceptance_full.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("device_acceptance_full", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def fake_root(tmp_path: Path) -> Path:
    (tmp_path / "clean_mod.py").write_text("VALUE = 42\n", encoding="utf-8")
    (tmp_path / "broken_mod.py").write_text("raise ImportError('boom')\n", encoding="utf-8")
    pkg = tmp_path / "badpkg"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("raise ImportError('pkg-init-block')\n", encoding="utf-8")
    (pkg / "good.py").write_text("X = 1\n", encoding="utf-8")
    (tmp_path / "symbol_mod.py").write_text("has_this = True\n", encoding="utf-8")
    return tmp_path


def test_passed_on_clean_module(mod, fake_root):
    detail, ok = mod.probe_module("clean_mod.py", fake_root)
    assert ok is True and detail["import"] == "ok"
    assert detail["via"] in ("package", "file")


def test_failed_on_broken_module(mod, fake_root):
    detail, ok = mod.probe_module("broken_mod.py", fake_root)
    assert ok is False
    assert "boom" in detail["import"]


def test_file_load_fallback_when_package_init_blocks(mod, fake_root):
    detail, ok = mod.probe_module("badpkg/good.py", fake_root)
    assert ok is True
    assert detail["via"] == "file"


def test_symbols_are_informational_only(mod, fake_root):
    detail, ok = mod.probe_module("symbol_mod.py", fake_root, ["has_this", "not_there"])
    assert ok is True  # غياب رمز لا يُفشل الفحص
    assert detail["symbols"] == {"has_this": True, "not_there": False}


def test_merged_scope_is_skipped(mod):
    report = mod.build_report(modules={}, merged={"20": "note-20"})
    entry = next(r for r in report["results"] if r["system"] == "20")
    assert entry["status"] == "skipped"
    assert entry["details"]["reason"] == "merged_scope"


def test_report_schema(mod, fake_root):
    report = mod.build_report(
        modules={"7": ["clean_mod.py"], "9": ["broken_mod.py"]},
        merged={"23": "n"}, root=fake_root)
    assert report["script"] == "scripts/device_acceptance_full.py"
    assert report["generated_at"]
    assert report["summary"]["passed"] == 1
    assert report["summary"]["failed"] == 1
    assert report["summary"]["skipped"] == 1
    assert len(report["results"]) == 3
    assert all({"system", "name", "status", "details", "seconds"} <= set(r) for r in report["results"])
    assert "manual_followups" in report["summary"]


def test_report_written_to_out_dir(mod, fake_root, tmp_path: Path):
    report = mod.build_report(modules={"7": ["clean_mod.py"]}, merged={}, root=fake_root)
    out_dir = tmp_path / "reports"
    path = mod.write_report(report, out_dir)
    assert path.parent == out_dir
    assert path.name.startswith("device-acceptance-full-") and path.name.endswith(".json")
    loaded = json.loads(path.read_text(encoding="utf-8"))
    assert loaded["results"][0]["system"] == "7"


def test_probe_never_modifies_module_files(mod, fake_root):
    target = fake_root / "clean_mod.py"
    before = target.read_bytes()
    mod.build_report(modules={"7": ["clean_mod.py", "broken_mod.py"]}, merged={}, root=fake_root)
    assert target.read_bytes() == before
