# -*- coding: utf-8 -*-
"""اختبارات محلل INI — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_ini_parser.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_ini_parser", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


SAMPLE = """
; تعليق علوي
[ui]
theme = dark
lang = ar

# تعليق داخلي
[network]
timeout = 30
host = veio.local
"""


def test_parse_basic_sections(mod):
    sections = mod.parse_ini(SAMPLE)
    assert sections["ui"] == {"theme": "dark", "lang": "ar"}
    assert sections["network"] == {"timeout": "30", "host": "veio.local"}


def test_values_stay_strings(mod):
    sections = mod.parse_ini(SAMPLE)
    assert sections["network"]["timeout"] == "30"


def test_key_outside_section_rejected(mod):
    with pytest.raises(mod.IniError):
        mod.parse_ini("orphan = 1\n[section]\nkey = v")


def test_duplicate_key_in_same_section_rejected(mod):
    with pytest.raises(mod.IniError):
        mod.parse_ini("[a]\nk = 1\nk = 2")


def test_same_key_in_different_sections_ok(mod):
    sections = mod.parse_ini("[a]\nk = 1\n[b]\nk = 2")
    assert sections["a"]["k"] == "1" and sections["b"]["k"] == "2"


def test_duplicate_section_rejected(mod):
    with pytest.raises(mod.IniError):
        mod.parse_ini("[a]\nk = 1\n[a]\nj = 2")


def test_line_without_equals_rejected(mod):
    with pytest.raises(mod.IniError):
        mod.parse_ini("[a]\nسطر تالف")


def test_empty_section_name_rejected(mod):
    with pytest.raises(mod.IniError):
        mod.parse_ini("[]\nk = 1")


def test_empty_text_rejected(mod):
    with pytest.raises(mod.IniError):
        mod.parse_ini("")
    with pytest.raises(mod.IniError):
        mod.parse_ini("# تعليق فقط")


def test_query_and_flat(mod):
    sections = mod.parse_ini(SAMPLE)
    assert mod.query_ini(sections, "ui.theme") == "dark"
    assert mod.query_ini(sections, "network.timeout") == "30"
    flat = mod.to_flat(sections)
    assert list(flat.keys()) == sorted(flat.keys())
    assert flat["ui.theme"] == "dark"


def test_query_rejections(mod):
    sections = mod.parse_ini(SAMPLE)
    with pytest.raises(mod.IniError):
        mod.query_ini(sections, "ghost.key")
    with pytest.raises(mod.IniError):
        mod.query_ini(sections, "ui.ghost")
    with pytest.raises(mod.IniError):
        mod.query_ini(sections, "بلا نقطة")
