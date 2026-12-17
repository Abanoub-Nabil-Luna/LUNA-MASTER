# -*- coding: utf-8 -*-
"""اختبارات مُصيّر القوالب — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_template_renderer.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_template_renderer", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def renderer(mod):
    return mod.TemplateRenderer()


def test_simple_substitution(renderer):
    assert renderer.render("مرحبًا {name}!", {"name": "لونا"}) == "مرحبًا لونا!"


def test_multiple_keys_ordered(renderer):
    result = renderer.render("{a} ثم {b} ثم {a}", {"a": "1", "b": "2"})
    assert result == "1 ثم 2 ثم 1"


def test_escaped_braces_literal(renderer):
    result = renderer.render("{{ حرفي }} و {x}", {"x": "قيمة"})
    assert result == "{ حرفي } و قيمة"


def test_missing_key_named(renderer):
    with pytest.raises(mod.TemplateError) as exc:
        renderer.render("نقص {missing_key} هنا", {"a": "1"})
    assert "missing_key" in str(exc.value)


def test_no_chained_expansion(renderer):
    result = renderer.render("{outer}", {"outer": "{inner}"})
    assert result == "{inner}"  # حرفية — لا توسع ثانٍ


def test_validate_unbalanced(renderer):
    for bad in ("{فتح", "إغلاق}", "{{", "}}", "{a{b}}"):
        with pytest.raises(mod.TemplateError):
            renderer.validate(bad)


def test_validate_empty_key(renderer):
    with pytest.raises(mod.TemplateError):
        renderer.validate("فارغ {} نهاية")
    with pytest.raises(mod.TemplateError):
        renderer.validate("فارغ {   } نهاية")


def test_values_not_dict(renderer, mod):
    with pytest.raises(mod.TemplateError):
        renderer.render("{a}", [("a", "1")])


def test_value_type_safe(renderer, mod):
    assert renderer.render("{n}", {"n": 42}) == "42"
    assert renderer.render("{f}", {"f": 1.5}) == "1.5"
    for bad_value in (True, [1], None, {"d": 1}):
        with pytest.raises(mod.TemplateError):
            renderer.render("{k}", {"k": bad_value})


def test_keys_listing_dedup(renderer):
    assert renderer.keys("{a}/{b}/{a}") == ["a", "b"]
    with pytest.raises(mod.TemplateError):
        renderer.keys("{كسر")


def test_template_length_limit(renderer, mod):
    tiny = mod.TemplateRenderer(max_template_len=20)
    with pytest.raises(mod.TemplateError):
        tiny.render("س" * 30, {})
    with pytest.raises(mod.TemplateError):
        mod.TemplateRenderer(max_template_len=5)


def test_non_string_template(renderer, mod):
    for bad in (42, None, [""], 1.5):
        with pytest.raises(mod.TemplateError):
            renderer.render(bad, {})
