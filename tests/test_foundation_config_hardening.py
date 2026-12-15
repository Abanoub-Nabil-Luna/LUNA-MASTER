from __future__ import annotations

import json

import pytest

from modules.foundation.config import (
    _MAX_CONFIG_BYTES,
    load_validated_config,
    validate_config,
)


def test_validate_config_rejects_non_mapping_schema_and_config():
    clean, errors = validate_config([], {"name": "VEIO"})
    assert clean == {}
    assert errors == ["schema: expected dict"]

    clean, errors = validate_config({"name": {"type": "str"}}, ["VEIO"])
    assert clean == {}
    assert errors == ["config: expected dict"]


def test_validate_config_rejects_malformed_rules_and_unknown_types():
    clean, errors = validate_config(
        {
            "broken": "not-a-rule",
            "unknown": {"type": "path"},
            "bad-required": {"type": "str", "required": "yes"},
        },
        {},
    )
    assert clean == {}
    assert len(errors) == 3
    assert any("schema rule must be a dict" in item for item in errors)
    assert any("unknown schema type" in item for item in errors)
    assert any("required must be bool" in item for item in errors)


@pytest.mark.parametrize("value", [True, float("nan"), float("inf"), float("-inf")])
def test_validate_config_rejects_boolean_or_non_finite_numeric_values(value):
    clean, errors = validate_config(
        {"limit": {"type": "float"}, "count": {"type": "int"}},
        {"limit": value, "count": value},
    )
    assert clean == {}
    assert errors


def test_validate_config_checks_and_copies_defaults():
    default = {"nested": [1, 2]}
    schema = {
        "options": {"type": "dict", "default": default},
        "limit": {"type": "float", "default": float("nan")},
    }
    clean, errors = validate_config(schema, {})
    assert clean == {"options": {"nested": [1, 2]}}
    assert any("invalid default" in item for item in errors)
    clean["options"]["nested"].append(3)
    assert default == {"nested": [1, 2]}


def test_validate_config_rejects_invalid_schema_bounds_and_choices():
    _, bad_bound = validate_config(
        {"limit": {"type": "float", "min": float("nan")}},
        {"limit": 3},
    )
    assert any("schema min must be a finite number" in item for item in bad_bound)

    _, bad_choices = validate_config(
        {"mode": {"type": "str", "choices": "not-a-sequence"}},
        {"mode": "safe"},
    )
    assert any("schema choices must be a list" in item for item in bad_choices)


def test_load_validated_config_rejects_non_object_json(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps(["not", "an", "object"]), encoding="utf-8")
    clean, errors = load_validated_config(path, {"enabled": {"type": "bool", "default": True}})
    assert clean == {"enabled": True}
    assert any("config: expected dict" in item for item in errors)


def test_load_validated_config_refuses_symlinked_file(tmp_path):
    outside = tmp_path / "outside.json"
    outside.write_text('{"enabled": true}', encoding="utf-8")
    linked = tmp_path / "config.json"
    try:
        linked.symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("file symlinks are unavailable on this platform")

    clean, errors = load_validated_config(linked, {"enabled": {"type": "bool", "default": False}})
    assert clean == {"enabled": False}
    assert any("unsafe config path" in item for item in errors)


def test_load_validated_config_refuses_oversized_files(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(" " * (_MAX_CONFIG_BYTES + 1), encoding="utf-8")
    clean, errors = load_validated_config(path, {"enabled": {"type": "bool", "default": False}})
    assert clean == {"enabled": False}
    assert any("exceeds the size limit" in item for item in errors)


def test_load_validated_config_missing_file_uses_defaults(tmp_path):
    clean, errors = load_validated_config(
        tmp_path / "missing.json",
        {"enabled": {"type": "bool", "default": True}},
    )
    assert clean == {"enabled": True}
    assert errors == []



def test_validate_config_rejects_huge_schema_bounds_without_overflow():
    huge = 10 ** 1000
    clean, errors = validate_config(
        {"count": {"type": "int", "min": huge}},
        {"count": 1},
    )
    assert clean == {}
    assert any("min bound" in item for item in errors)


def test_optional_none_default_is_preserved():
    clean, errors = validate_config(
        {"optional": {"type": "str", "default": None}},
        {},
    )
    assert clean == {"optional": None}
    assert errors == []


def test_load_validated_config_rejects_null_root(tmp_path):
    path = tmp_path / "config.json"
    path.write_text("null", encoding="utf-8")
    clean, errors = load_validated_config(
        path, {"enabled": {"type": "bool", "default": False}}
    )
    assert clean == {"enabled": False}
    assert any("JSON root must be an object" in item for item in errors)
