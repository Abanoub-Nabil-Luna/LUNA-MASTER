"""اختبارات luna_semver — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_semver import (
    bump,
    bump_prerelease,
    compare,
    format_version,
    is_valid,
    max_version,
    parse,
    satisfies,
    sort_versions,
)


def test_parse_basic():
    parts = parse("1.2.3")
    assert parts == {"major": 1, "minor": 2, "patch": 3, "prerelease": "", "build": ""}


def test_parse_full():
    parts = parse("2.0.1-rc.1+build.5")
    assert parts["prerelease"] == "rc.1"
    assert parts["build"] == "build.5"


def test_parse_v_prefix():
    assert parse("v1.0.0")["major"] == 1


def test_parse_invalid():
    for bad in ["1.2", "a.b.c", "1.2.3.4", "01.2.3", "1.2.3-"]:
        try:
            parse(bad)
            assert False, "expected ValueError for " + bad
        except ValueError:
            pass


def test_is_valid():
    assert is_valid("1.0.0") is True
    assert is_valid("1.0") is False


def test_format_roundtrip():
    text = "1.2.3-beta.2+build7"
    assert format_version(parse(text)) == text


def test_compare_core():
    assert compare("1.0.0", "2.0.0") < 0
    assert compare("2.1.0", "2.0.9") > 0
    assert compare("1.2.3", "1.2.3") == 0


def test_compare_prerelease_lower():
    assert compare("1.0.0-alpha", "1.0.0") < 0
    assert compare("1.0.0-alpha", "1.0.0-beta") < 0
    assert compare("1.0.0-alpha.2", "1.0.0-alpha.10") < 0
    assert compare("1.0.0-1", "1.0.0-alpha") < 0


def test_sort_versions():
    got = sort_versions(["1.0.0", "0.9.0", "1.0.0-rc.1", "2.0.0", "1.0.1"])
    assert got == ["0.9.0", "1.0.0-rc.1", "1.0.0", "1.0.1", "2.0.0"]


def test_max_version():
    assert max_version(["1.0.0", "1.9.9", "1.10.0"]) == "1.10.0"


def test_max_empty():
    try:
        max_version([])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_bump():
    assert bump("1.2.3", "patch") == "1.2.4"
    assert bump("1.2.3", "minor") == "1.3.0"
    assert bump("1.2.3", "major") == "2.0.0"


def test_bump_drops_pre():
    assert bump("1.0.0-rc.1", "patch") == "1.0.1"


def test_bump_unknown_part():
    try:
        bump("1.0.0", "mega")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_bump_prerelease():
    assert bump_prerelease("1.0.0", "rc") == "1.0.0-rc.1"
    assert bump_prerelease("1.0.0-rc.1") == "1.0.0-rc.2"


def test_satisfies_caret():
    assert satisfies("1.4.2", "^1.2.0") is True
    assert satisfies("2.0.0", "^1.2.0") is False
    assert satisfies("0.3.1", "^0.3.0") is True
    assert satisfies("0.4.0", "^0.3.0") is False


def test_satisfies_tilde():
    assert satisfies("1.2.9", "~1.2.0") is True
    assert satisfies("1.3.0", "~1.2.0") is False


def test_satisfies_wildcard():
    assert satisfies("1.2.9", "1.2.*") is True
    assert satisfies("1.3.0", "1.2.*") is False
    assert satisfies("9.9.9", "*") is True


def test_satisfies_operators():
    assert satisfies("2.0.0", ">=1.0.0") is True
    assert satisfies("0.9.0", ">=1.0.0") is False
    assert satisfies("1.0.0", "=1.0.0") is True
    assert satisfies("1.0.1", "<1.0.2") is True
