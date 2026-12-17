"""اختبارات luna_ipv4_cidr — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_ipv4_cidr import (
    broadcast_address,
    contains,
    format_ip,
    host_count,
    is_private,
    is_valid_ip,
    iterate_hosts,
    mask_to_prefix,
    network_address,
    parse_cidr,
    parse_ip,
    prefix_to_mask,
)


def test_parse_and_format():
    assert parse_ip("192.168.1.1") == 0xC0A80101
    assert format_ip(0xC0A80101) == "192.168.1.1"
    assert format_ip(0) == "0.0.0.0"
    assert format_ip(0xFFFFFFFF) == "255.255.255.255"


def test_parse_invalid_raises():
    for bad in ["1.2.3", "1.2.3.4.5", "256.1.1.1", "01.2.3.4", "a.b.c.d", ""]:
        try:
            parse_ip(bad)
            assert False, "expected ValueError for " + bad
        except ValueError:
            pass


def test_is_valid_ip():
    assert is_valid_ip("10.0.0.1") is True
    assert is_valid_ip("10.0.0.256") is False
    assert is_valid_ip("10.0.0") is False


def test_mask_prefix_round_trip():
    assert mask_to_prefix("255.255.255.0") == 24
    assert mask_to_prefix("255.255.0.0") == 16
    assert mask_to_prefix("0.0.0.0") == 0
    assert prefix_to_mask(24) == "255.255.255.0"
    assert prefix_to_mask(0) == "0.0.0.0"
    assert prefix_to_mask(32) == "255.255.255.255"


def test_non_contiguous_mask_raises():
    try:
        mask_to_prefix("255.0.255.0")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_parse_cidr():
    network, prefix = parse_cidr("192.168.1.130/26")
    assert prefix == 26
    assert network_address("192.168.1.130/26") == "192.168.1.128"
    assert broadcast_address("192.168.1.130/26") == "192.168.1.191"


def test_parse_cidr_invalid():
    for bad in ["1.2.3.4", "1.2.3.4/33", "1.2.3.4/x", ""]:
        try:
            parse_cidr(bad)
            assert False, "expected ValueError for " + bad
        except ValueError:
            pass


def test_host_count():
    assert host_count("10.0.0.0/24") == 254
    assert host_count("10.0.0.0/24", count_network=True) == 256
    assert host_count("10.0.0.0/30") == 2
    assert host_count("10.0.0.0/32") == 1
    assert host_count("10.0.0.0/31") == 2


def test_contains():
    assert contains("192.168.1.0/24", "192.168.1.55") is True
    assert contains("192.168.1.0/24", "192.168.2.55") is False
    assert contains("0.0.0.0/0", "8.8.8.8") is True
    assert contains("10.0.0.0/8", "10.255.255.255") is True


def test_iterate_hosts():
    hosts = iterate_hosts("192.168.1.0/29", limit=10)
    assert hosts == ["192.168.1.1", "192.168.1.2", "192.168.1.3", "192.168.1.4", "192.168.1.5", "192.168.1.6"]
    assert len(iterate_hosts("10.0.0.0/24", limit=5)) == 5


def test_is_private():
    assert is_private("10.1.2.3") is True
    assert is_private("172.16.0.1") is True
    assert is_private("172.32.0.1") is False
    assert is_private("192.168.100.7") is True
    assert is_private("127.0.0.1") is True
    assert is_private("8.8.8.8") is False
