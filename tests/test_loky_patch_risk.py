# -*- coding: utf-8 -*-
"""اختبارات تقييم مخاطر الرقع — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "loky_patch_risk.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("loky_patch_risk", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def file(path="docs/readme.md", added=10, removed=2, deleted=False):
    return {"path": path, "lines_added": added, "lines_removed": removed, "deleted": deleted}


def test_trivial_doc_patch_is_low(mod):
    risk = mod.assess_patch([file(added=30, removed=10)], touches_tests=True)
    assert risk.score == 0 and risk.level == "منخفض" and risk.reasons == ()


def test_sensitive_path_raises_40(mod):
    risk = mod.assess_patch([file(path="modules/core/veio_kernel.py")], touches_tests=True)
    assert risk.score == 40
    assert any("ملفات حساسة" in reason for reason in risk.reasons)
    assert mod.assess_patch([file(path="docs/فرع/core/داخلي.py")], touches_tests=True).score == 40


def test_sensitive_markers_variants(mod):
    for path in ("app/auth/login.py", "configs/secrets.env", "db/migration_01.sql", "gate/permission.py"):
        assert mod.assess_patch([file(path=path)], touches_tests=True).score == 40


def test_churn_bands(mod):
    small = mod.assess_patch([file(added=120, removed=31)], touches_tests=True)
    assert small.score == 0 and "حجم" not in "".join(small.reasons)
    medium = mod.assess_patch([file(added=150, removed=1)], touches_tests=True)
    assert medium.score == 18 and medium.level == "منخفض"
    big = mod.assess_patch([file(added=300, removed=101)], touches_tests=True)
    assert big.score == 30 and big.level == "منخفض"


def test_missing_tests_adds_20(mod):
    risk = mod.assess_patch([file(added=5)], touches_tests=False)
    assert risk.score == 20
    assert any("لا اختبارات" in reason for reason in risk.reasons)
    safe = mod.assess_patch([file(path="tests/test_x.py", added=5)], touches_tests=False)
    assert safe.score == 0
    with_tests = mod.assess_patch([file(added=5)], touches_tests=True)
    assert with_tests.score == 0


def test_deletion_adds_10(mod):
    risk = mod.assess_patch([file(deleted=True)], touches_tests=True)
    assert risk.score == 10 and any("تحذف 1 ملفًا" in r for r in risk.reasons)


def test_composition_and_cap(mod):
    files = [file(path="core/x.py", added=200, removed=200, deleted=True) for _ in range(2)]
    risk = mod.assess_patch(files, touches_tests=False)
    assert risk.score == min(100, 40 + 30 + 20 + 10)
    assert risk.level == "عالٍ"
    assert [r for r in risk.reasons][0].startswith("ملفات حساسة")


def test_validation(mod):
    with pytest.raises(mod.PatchRiskError):
        mod.assess_patch([])
    with pytest.raises(mod.PatchRiskError):
        mod.assess_patch([file(), "خيط"])
    with pytest.raises(mod.PatchRiskError):
        mod.assess_patch([file(added=-1)])
    with pytest.raises(mod.PatchRiskError):
        mod.assess_patch([file(removed=True)])


def test_levels_boundaries(mod):
    assert mod._level(24) == "منخفض"
    assert mod._level(25) == "متوسط"
    assert mod._level(54) == "متوسط"
    assert mod._level(55) == "عالٍ"
