"""اختبارات luna_version_sort — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_version_sort import (
    bump,
    compare,
    is_older,
    max_version,
    min_version,
    parse_version,
    satisfies,
    sort_versions,
)


def test_compare_numeric():
    assert compare("1.2.9", "1.2.10") == -1
    assert compare("2.0", "1.9.9") == 1
    assert compare("1.0.0", "1.0.0") == 0


def test_compare_alpha():
    assert compare("1.0a", "1.0b") == -1
    assert compare("1.0", "1.0b") == -1


def test_compare_suffix():
    assert compare("1.0-rc1", "1.0") == 1
    assert compare("1.0-a", "1.0-b") == -1


def test_parse_version():
    parts, suffix = parse_version("1.2.3-beta")
    assert (0, 1) in parts and (0, 2) in parts and (0, 3) in parts
    assert suffix == "beta"


def test_sort_versions():
    out = sort_versions(["1.10", "1.2", "1.9", "0.9"])
    assert out == ["0.9", "1.2", "1.9", "1.10"]


def test_is_older():
    assert is_older("1.0", "2.0") is True
    assert is_older("2.0", "1.0") is False


def test_max_min():
    versions = ["1.0", "3.2.1", "2.5"]
    assert max_version(versions) == "3.2.1"
    assert min_version(versions) == "1.0"


def test_max_empty():
    try:
        max_version([])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_satisfies():
    assert satisfies("1.5.0", ">=1.2.0") is True
    assert satisfies("1.0.0", ">=1.2.0") is False
    assert satisfies("2.0.0", "<3") is True
    assert satisfies("1.0.0", "==1.0.0") is True
    assert satisfies("1.1.0", "!=1.1.0") is False


def test_satisfies_bad_spec():
    try:
        satisfies("1.0", "1.0")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_bump():
    assert bump("1.2.3") == "1.2.4"
    assert bump("1.2.3", "minor") == "1.3.0"
    assert bump("1.2.3", "major") == "2.0.0"
    assert bump("1.2.3-alpha", "patch") == "1.2.4-alpha"


def test_bump_bad_part():
    try:
        bump("1.0.0", "build")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_bump_short_version():
    assert bump("1.2") == "1.2.1"
