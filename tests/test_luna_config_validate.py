"""اختبارات luna_config_validate — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_config_validate import (
    check_bounds,
    dump_sorted,
    normalize_defaults,
    required_keys_present,
    validate_rules,
)


def test_validate_rules():
    rules = {"port": (int, True), "host": (str, True), "debug": (bool, False)}
    config = {"port": 8080, "host": "localhost"}
    assert validate_rules(config, rules) == []


def test_missing_required():
    rules = {"db_url": (str, True)}
    assert validate_rules({}, rules) == ["db_url: missing"]


def test_wrong_type():
    rules = {"port": (int, True)}
    errors = validate_rules({"port": "80"}, rules)
    assert errors == ["port: wrong type"]
    errors = validate_rules({"port": True}, rules)
    assert errors == ["port: wrong type"]


def test_bounds():
    bounds = {"port": (1, 65535)}
    assert check_bounds({"port": 8080}, bounds) == []
    assert check_bounds({"port": 99999}, bounds) == ["port: out of bounds"]
    assert check_bounds({}, bounds) == []


def test_required_present():
    assert required_keys_present({"a": 1}, ["a"]) == []
    assert required_keys_present({}, ["a"]) == ["a"]


def test_defaults_and_dump():
    merged = normalize_defaults({"a": 2}, {"a": 1, "b": 3})
    assert merged == {"a": 2, "b": 3}
    assert dump_sorted({"b": 2, "a": 1}) == ["a=1", "b=2"]
