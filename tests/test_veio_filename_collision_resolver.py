# -*- coding: utf-8 -*-
"""اختبارات حلّ تعارض الأسماء (veio_filename_collision_resolver) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_filename_collision_resolver.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_filename_collision_resolver", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_no_collision_returns_same(mod):
    assert mod.resolve_name("a.txt", set()) == "a.txt"


def test_first_collision_appends_two(mod):
    assert mod.resolve_name("a.txt", {"a.txt"}) == "a (2).txt"


def test_second_collision_appends_three(mod):
    existing = {"a.txt", "a (2).txt"}
    assert mod.resolve_name("a.txt", existing) == "a (3).txt"


def test_extension_preserved(mod):
    assert mod.resolve_name("report.pdf", {"report.pdf"}) == "report (2).pdf"


def test_hidden_file_no_extension(mod):
    assert mod.resolve_name(".gitignore", {".gitignore"}) == ".gitignore (2)"


def test_split_name_contract(mod):
    assert mod.split_name("a.b.c") == ("a.b", ".c")
    assert mod.split_name("plain") == ("plain", "")
    assert mod.split_name(".hidden") == (".hidden", "")


def test_existing_iterable_accepted(mod):
    assert mod.resolve_name("a.txt", ["a.txt"]) == "a (2).txt"


def test_plan_batch_unique_outputs(mod):
    planned = mod.plan_batch(["a.txt", "a.txt", "b.txt"], set())
    assert planned == ["a.txt", "a (2).txt", "b.txt"]
    assert len(set(planned)) == len(planned)


def test_plan_batch_respects_existing(mod):
    planned = mod.plan_batch(["a.txt"], {"a.txt"})
    assert planned == ["a (2).txt"]


def test_exhausted_tries_raises(mod):
    existing = {"a.txt", "a (2).txt"}
    with pytest.raises(mod.CollisionError):
        mod.resolve_name("a.txt", existing, 1)


def test_reject_empty_name(mod):
    with pytest.raises(mod.CollisionError):
        mod.resolve_name("", set())


def test_reject_non_string(mod):
    with pytest.raises(mod.CollisionError):
        mod.resolve_name(42, set())


def test_reject_bad_max_tries(mod):
    with pytest.raises(mod.CollisionError):
        mod.resolve_name("a.txt", set(), 0)
    with pytest.raises(mod.CollisionError):
        mod.resolve_name("a.txt", set(), True)


def test_reject_bad_batch_type(mod):
    with pytest.raises(mod.CollisionError):
        mod.plan_batch("a.txt", set())


def test_error_is_value_error(mod):
    assert issubclass(mod.CollisionError, ValueError)

