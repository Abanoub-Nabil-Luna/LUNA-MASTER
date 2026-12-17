# -*- coding: utf-8 -*-
"""اختبارات لينت مخططات الأدوات — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_tool_schema_lint.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_tool_schema_lint", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def good_schema(name="search_notes", desc="يبحث في ملاحظات المستخدم المحلية"):
    return {
        "name": name,
        "description": desc,
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "نص البحث"},
            },
            "required": ["query"],
        },
    }


def test_valid_schema_passes_clean(mod):
    report = mod.lint_tool_schema(good_schema())
    assert report["valid"] is True and report["errors"] == [] and report["warnings"] == []


def test_missing_required_property_is_error(mod):
    schema = good_schema()
    schema["parameters"]["required"].append("ghost")
    report = mod.lint_tool_schema(schema)
    assert report["valid"] is False
    codes = [error["code"] for error in report["errors"]]
    assert "E_REQUIRED_UNKNOWN" in codes
    assert any("parameters.required.ghost" in error["path"] for error in report["errors"])


def test_bad_parameter_type_is_error(mod):
    schema = good_schema()
    schema["parameters"]["type"] = "bananas"
    report = mod.lint_tool_schema(schema)
    assert report["valid"] is False
    assert report["errors"][0]["code"] == "E_PARAMS_BAD_TYPE"


def test_non_object_parameters_is_error(mod):
    report = mod.lint_tool_schema({"name": "x_tool", "description": "وصف مقبول طويل", "parameters": [1]})
    assert report["valid"] is False
    assert report["errors"][0]["code"] == "E_PARAMS_NOT_OBJECT"


def test_property_bad_type_and_names(mod):
    schema = good_schema()
    schema["parameters"]["properties"]["BAD-NAME"] = {"type": "nope"}
    report = mod.lint_tool_schema(schema)
    codes = [error["code"] for error in report["errors"]]
    assert "E_PROP_NAME" in codes and "E_PROP_BAD_TYPE" in codes


def test_missing_description_warns_only(mod):
    schema = good_schema()
    schema["parameters"]["properties"]["query"].pop("description")
    report = mod.lint_tool_schema(schema)
    assert report["valid"] is True
    assert [warning["code"] for warning in report["warnings"]] == ["W_PROP_NO_DESC"]


def test_tool_description_warns(mod):
    report = mod.lint_tool_schema(good_schema(desc=""))
    assert report["valid"] is True
    assert any(warning["code"] == "W_NO_DESCRIPTION" for warning in report["warnings"])


def test_bad_tool_names(mod):
    assert mod.lint_tool_schema(good_schema(name=""))["errors"][0]["code"] == "E_NAME_MISSING"
    assert mod.lint_tool_schema(good_schema(name="Bad-Tool"))["errors"][0]["code"] == "E_NAME_FORMAT"


def test_catalog_all_valid_and_duplicate_detection(mod):
    catalog = mod.lint_tool_catalog([good_schema("a_tool"), good_schema("b_tool")])
    assert catalog["all_valid"] is True and catalog["count"] == 2
    with pytest.raises(mod.SchemaLintError):
        mod.lint_tool_catalog([good_schema("same_tool"), good_schema("same_tool")])


def test_catalog_rejects_mapping_and_garbage(mod):
    with pytest.raises(mod.SchemaLintError):
        mod.lint_tool_catalog(good_schema())
    with pytest.raises(mod.SchemaLintError):
        mod.lint_tool_catalog([good_schema(), 42])
