"""اختبارات luna_ip_check — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_ip_check import (
    int_to_ipv4,
    ipv4_to_int,
    is_private_ipv4,
    is_valid_ipv4,
    subnet_mask_to_prefix,
)


def test_valid():
    assert is_valid_ipv4("192.168.1.1") is True
    assert is_valid_ipv4("0.0.0.0") is True
    assert is_valid_ipv4("255.255.255.255") is True
    assert is_valid_ipv4("256.1.1.1") is False
    assert is_valid_ipv4("1.2.3") is False
    assert is_valid_ipv4("01.2.3.4") is False
    assert is_valid_ipv4("a.b.c.d") is False


def test_round_trip():
    for text in ("0.0.0.0", "192.168.1.1", "255.255.255.255"):
        assert int_to_ipv4(ipv4_to_int(text)) == text


def test_to_int():
    assert ipv4_to_int("0.0.0.1") == 1
    assert ipv4_to_int("255.255.255.255") == 0xFFFFFFFF


def test_private():
    assert is_private_ipv4("10.0.0.1") is True
    assert is_private_ipv4("172.16.0.1") is True
    assert is_private_ipv4("172.32.0.1") is False
    assert is_private_ipv4("192.168.0.1") is True
    assert is_private_ipv4("127.0.0.1") is True
    assert is_private_ipv4("8.8.8.8") is False


def test_mask():
    assert subnet_mask_to_prefix("255.255.255.0") == 24
    assert subnet_mask_to_prefix("255.0.0.0") == 8
    assert subnet_mask_to_prefix("0.0.0.0") == 0


def test_mask_bad():
    try:
        subnet_mask_to_prefix("255.0.255.0")
        assert False, "expected ValueError"
    except ValueError:
        pass
