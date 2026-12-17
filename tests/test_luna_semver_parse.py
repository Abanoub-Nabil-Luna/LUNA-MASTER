"""اختبارات luna_semver_parse — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_semver_parse import (
    bump_version,
    compare_versions,
    format_version,
    is_stable,
    parse_version,
)


def test_parse():
    parsed = parse_version("1.2.3")
    assert parsed["major"] == 1 and parsed["minor"] == 2 and parsed["patch"] == 3
    parsed = parse_version("2.0.0-alpha.1+build.5")
    assert parsed["prerelease"] == "alpha.1"
    assert parsed["build"] == "build.5"


def test_parse_bad():
    try:
        parse_version("1.2")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_compare():
    assert compare_versions("1.0.0", "1.0.1") == -1
    assert compare_versions("2.0.0", "1.9.9") == 1
    assert compare_versions("1.2.3", "1.2.3") == 0
    assert compare_versions("1.0.0-alpha", "1.0.0") == -1


def test_bump():
    assert bump_version("1.2.3") == "1.2.4"
    assert bump_version("1.2.3", "minor") == "1.3.0"
    assert bump_version("1.2.3", "major") == "2.0.0"


def test_format():
    parsed = parse_version("1.2.3-beta")
    assert format_version(parsed) == "1.2.3-beta"


def test_stable():
    assert is_stable("1.0.0") is True
    assert is_stable("1.0.0-rc.1") is False
