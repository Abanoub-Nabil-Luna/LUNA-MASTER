# -*- coding: utf-8 -*-
"""اختبارات قبول المسارات — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "memory" / "loky_path_acceptance.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("loky_path_acceptance", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_simple_drive_path_accepted(mod):
    verdict = mod.accept_path("C:\\Users\\me\\doc.txt")
    assert verdict.ok and verdict.reasons == ()


def test_relative_path_without_root_rejected(mod):
    verdict = mod.accept_path("folder\\file.txt", allow_root="C:\\work")
    assert not verdict.ok and any("نسبي" in r for r in verdict.reasons)


def test_drive_letter_validation(mod):
    verdict = mod.accept_path("1C:\\x")
    assert not verdict.ok


def test_dot_jump_rejected(mod):
    for path in ("C:\\a\\..\\b", "\\\\srv\\share\\..\\x"):
        assert not mod.accept_path(path).ok


def test_forbidden_chars_rejected(mod):
    for path in ("C:\\a<b", "C:\\a|b", "C:\\a?b", "C:\\a*b", 'C:\\a"b'):
        verdict = mod.accept_path(path)
        assert not verdict.ok and any("محجوزة" in r or "توجيه" in r for r in verdict.reasons)


def test_env_vars_and_pipes_rejected(mod):
    assert not mod.accept_path("C:\\%TEMP%\\x").ok
    assert not mod.accept_path("C:\\a & calc").ok


def test_reserved_dos_names_rejected(mod):
    for name in ("con", "nul.txt", "COM1", "lpt3.log"):
        assert not mod.accept_path(f"C:\\data\\{name}").ok


def test_unc_needs_explicit_share(mod):
    assert not mod.accept_path("\\\\server\\").ok
    assert mod.accept_path("\\\\server\\share\\file.txt").ok
    verdict = mod.accept_path("\\\\server\\share\\x", allow_unc=False)
    assert not verdict.ok and any("UNC ممنوع" in r for r in verdict.reasons)


def test_allow_root_scope(mod):
    verdict = mod.accept_path("D:\\outside\\x", allow_root="C:\\work")
    assert not verdict.ok and any("خارج الجذر" in r for r in verdict.reasons)
    inside = mod.accept_path("C:\\work\\sub\\x", allow_root="C:\\work")
    assert inside.ok
    exact = mod.accept_path("C:\\work", allow_root="C:\\work")
    assert exact.ok


def test_accept_many_report(mod):
    report = mod.accept_many(["C:\\ok.txt", "C:\\bad..\\x", "\\\\srv\\share\\f"])
    assert report["counts"] == {"accept": 2, "reject": 1}
    assert len(report["rejected"]) == 1


def test_empty_path_rejected(mod):
    verdict = mod.accept_path("   ")
    assert not verdict.ok and "فارغ" in verdict.reasons[0]


def test_forward_slashes_normalized(mod):
    verdict = mod.accept_path("C:/Users/me/doc.txt")
    assert verdict.ok and "\\" in verdict.path
