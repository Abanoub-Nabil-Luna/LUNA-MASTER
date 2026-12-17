"""اختبارات luna_mac_address — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_mac_address import (
    from_int,
    is_broadcast,
    is_locally_administered,
    is_multicast,
    is_unicast,
    is_valid,
    next_mac,
    nic,
    normalize,
    oui,
    to_bare,
    to_colon,
    to_dash,
    to_dot,
    to_int,
)


def test_normalize_all_input_styles():
    assert normalize("AA:BB:CC:DD:EE:FF") == "aa:bb:cc:dd:ee:ff"
    assert normalize("aa-bb-cc-dd-ee-ff") == "aa:bb:cc:dd:ee:ff"
    assert normalize("aabb.ccdd.eeff") == "aa:bb:cc:dd:ee:ff"
    assert normalize("aabbccddeeff") == "aa:bb:cc:dd:ee:ff"
    assert normalize("AABBCCDDEEFF") == "aa:bb:cc:dd:ee:ff"


def test_normalize_invalid_raises():
    for bad in ["", "aabbcc", "zz:bb:cc:dd:ee:ff", "aa:bb:cc:dd:ee:fg", "aa bb cc dd ee ff gg"]:
        try:
            normalize(bad)
            assert False, "expected ValueError for " + bad
        except ValueError:
            pass


def test_is_valid():
    assert is_valid("AA-BB-CC-DD-EE-FF") is True
    assert is_valid("not a mac") is False
    assert is_valid("") is False


def test_output_formats():
    mac = "aabbccddeeff"
    assert to_colon(mac) == "aa:bb:cc:dd:ee:ff"
    assert to_dash(mac) == "aa-bb-cc-dd-ee-ff"
    assert to_dot(mac) == "aabb.ccdd.eeff"
    assert to_bare(mac) == "aabbccddeeff"
    assert to_bare(mac, upper=True) == "AABBCCDDEEFF"


def test_int_round_trip():
    value = to_int("aa:bb:cc:dd:ee:ff")
    assert value == 0xAABBCCDDEEFF
    assert from_int(value) == "aa:bb:cc:dd:ee:ff"


def test_from_int_range():
    assert from_int(0) == "00:00:00:00:00:00"
    assert from_int(0xFFFFFFFFFFFF) == "ff:ff:ff:ff:ff:ff"
    try:
        from_int(0x1000000000000)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_oui_and_nic():
    assert oui("aa:bb:cc:dd:ee:ff") == "aa:bb:cc"
    assert oui("aabbccddeeff", sep="-") == "aa-bb-cc"
    assert nic("aa:bb:cc:dd:ee:ff") == "dd:ee:ff"


def test_multicast_flags():
    assert is_multicast("01:00:5e:00:00:01") is True
    assert is_multicast("02:00:5e:00:00:01") is False
    assert is_unicast("02:00:5e:00:00:01") is True
    assert is_unicast("01:00:5e:00:00:01") is False


def test_local_admin_flag():
    assert is_locally_administered("02:xx".replace("xx", "00:00:00:00")) is True
    assert is_locally_administered("00:00:00:00:00:01") is False


def test_broadcast():
    assert is_broadcast("ff:ff:ff:ff:ff:ff") is True
    assert is_broadcast("ff:ff:ff:ff:ff:fe") is False


def test_next_mac():
    assert next_mac("aa:bb:cc:dd:ee:fe") == "aa:bb:cc:dd:ee:ff"
    assert next_mac("aa:bb:cc:dd:ee:ff") == "aa:bb:cc:dd:ef:00"
    assert next_mac("00:00:00:00:00:00", step=16) == "00:00:00:00:00:10"
    assert next_mac("ff:ff:ff:ff:ff:ff", step=2) == "00:00:00:00:00:01"
