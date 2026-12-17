# -*- coding: utf-8 -*-
"""اختبارات قواعد تحقق النماذج — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_form_validation_rules.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_form_validation_rules", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def form(mod):
    f = mod.FormValidationRules()
    f.add_field("اسم", {"required": True, "min_length": 2, "max_length": 20})
    f.add_field("عمر", {"min_value": 0, "max_value": 120})
    return f


def test_valid_form(form, mod):
    result = form.validate({"اسم": "أحمد", "عمر": 30})
    assert result["ok"] is True
    assert result["valid"] == ["اسم", "عمر"]
    assert result["errors"] == []


def test_required_missing(form):
    result = form.validate({"عمر": 30})
    assert result["ok"] is False
    assert result["errors"][0]["rule"] == "required"
    assert "إلزامي" in result["errors"][0]["reason"]


def test_length_bounds(form):
    result = form.validate({"اسم": "أ", "عمر": 30})
    assert any(e["rule"] == "min_length" for e in result["errors"])
    result2 = form.validate({"اسم": "س" * 21, "عمر": 30})
    assert any(e["rule"] == "max_length" for e in result2["errors"])


def test_numeric_bounds(form):
    result = form.validate({"اسم": "أحمد", "عمر": 150})
    assert any(e["rule"] == "max_value" for e in result["errors"])
    result2 = form.validate({"اسم": "أحمد", "عمر": -5})
    assert any(e["rule"] == "min_value" for e in result2["errors"])


def test_non_numeric_value_rejected(form):
    result = form.validate({"اسم": "أحمد", "عمر": "شاب"})
    assert any("ليست رقمية" in e["reason"] for e in result["errors"])


def test_allowed_chars(form, mod):
    f = mod.FormValidationRules()
    f.add_field("رمز", {"allowed_chars": "0123456789-"})
    ok = f.validate({"رمز": "123-45"})
    assert ok["ok"] is True
    bad = f.validate({"رمز": "12x45"})
    assert any(e["rule"] == "allowed_chars" for e in bad["errors"])
    assert "x" in bad["errors"][0]["reason"]


def test_error_ordering_follows_field_registration(form):
    result = form.validate({"اسم": "", "عمر": 999})
    fields_in_errors = [e["field"] for e in result["errors"]]
    assert fields_in_errors == sorted(fields_in_errors, key=["اسم", "عمر"].index)


def test_add_field_validation(mod):
    f = mod.FormValidationRules()
    for bad_field in ("", "   ", 42):
        with pytest.raises(mod.FormError):
            f.add_field(bad_field, {"required": True})
    with pytest.raises(mod.FormError):
        f.add_field("حقل", {})
    with pytest.raises(mod.FormError):
        f.add_field("حقل", {"unknown_rule": 1})
    with pytest.raises(mod.FormError):
        f.add_field("حقل", {"min_length": -1})
    with pytest.raises(mod.FormError):
        f.add_field("حقل", {"allowed_chars": ""})
    with pytest.raises(mod.FormError):
        f.add_field("حقل", {"required": "نعم"})


def test_rule_cross_validation(mod):
    f = mod.FormValidationRules()
    with pytest.raises(mod.FormError):
        f.add_field("حقل", {"min_length": 10, "max_length": 5})
    with pytest.raises(mod.FormError):
        f.add_field("حقل", {"min_value": 10, "max_value": 5})


def test_validate_values_not_dict(form, mod):
    with pytest.raises(mod.FormError):
        form.validate([("اسم", "أحمد")])


def test_optional_field_absent_is_valid(form):
    result = form.validate({"اسم": "أحمد"})
    assert result["ok"] is True  # عمر اختياري
    assert "عمر" in result["valid"]
