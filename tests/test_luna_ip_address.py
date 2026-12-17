"""اختبارات luna_ip_address — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_ip_address import (
    broadcast_of,
    cidr_contains,
    cidr_range,
    from_int,
    hosts_count,
    is_loopback,
    is_private,
    is_valid,
    iterate_cidr,
    mask_to_prefix,
    network_of,
    prefix_to_mask,
    reverse_ptr,
    to_int,
)


def test_to_int_and_back():
    assert to_int("0.0.0.1") == 1
    assert to_int("192.168.1.1") == 3232235777
    assert from_int(3232235777) == "192.168.1.1"
    assert from_int(to_int("10.0.0.255")) == "10.0.0.255"


def test_to_int_bad():
    for bad in ["", "1.2.3", "1.2.3.4.5", "1.2.3.999", "a.b.c.d"]:
        try:
            to_int(bad)
            assert False, "expected ValueError for " + bad
        except ValueError:
            pass


def test_is_valid():
    assert is_valid("8.8.8.8") is True
    assert is_valid("256.1.1.1") is False
    assert is_valid("x") is False


def test_is_private():
    assert is_private("10.1.2.3") is True
    assert is_private("192.168.0.1") is True
    assert is_private("172.16.5.5") is True
    assert is_private("8.8.8.8") is False


def test_is_loopback():
    assert is_loopback("127.0.0.1") is True
    assert is_loopback("128.0.0.1") is False


def test_masks():
    assert prefix_to_mask(24) == "255.255.255.0"
    assert prefix_to_mask(8) == "255.0.0.0"
    assert mask_to_prefix("255.255.255.0") == 24


def test_prefix_out_of_range():
    try:
        prefix_to_mask(33)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_network_broadcast():
    assert network_of("192.168.1.77", 24) == "192.168.1.0"
    assert broadcast_of("192.168.1.77", 24) == "192.168.1.255"


def test_hosts_count():
    assert hosts_count(24) == 254
    assert hosts_count(30) == 2
    assert hosts_count(32) == 1


def test_cidr_contains():
    assert cidr_contains("10.0.0.0/8", "10.1.2.3") is True
    assert cidr_contains("10.0.0.0/8", "11.0.0.1") is False
    assert cidr_contains("192.168.1.0/24", "192.168.1.200") is True


def test_cidr_range():
    first, last = cidr_range("192.168.1.0/24")
    assert first == "192.168.1.0" and last == "192.168.1.255"


def test_iterate_cidr():
    out = iterate_cidr("192.168.1.0/30")
    assert out == ["192.168.1.0", "192.168.1.1", "192.168.1.2", "192.168.1.3"]
    out2 = iterate_cidr("10.0.0.0/8", limit=3)
    assert len(out2) == 3


def test_reverse_ptr():
    assert reverse_ptr("8.8.4.4") == "4.4.8.8.in-addr.arpa"
