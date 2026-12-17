"""اختبارات luna_uuid_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_uuid_lite import (
    is_uuid,
    parse_uuid_parts,
    short_id,
    ulid,
    ulid_monotonic_check,
    ulid_timestamp,
    uuid4,
    uuid5,
)


def test_uuid4_format():
    value = uuid4()
    assert is_uuid(value) is True
    assert parse_uuid_parts(value)["version"] == 4


def test_uuid4_unique():
    values = {uuid4() for _ in range(50)}
    assert len(values) == 50


def test_uuid5_deterministic():
    a = uuid5("luna-user-42")
    b = uuid5("luna-user-42")
    assert a == b
    assert parse_uuid_parts(a)["version"] == 5


def test_is_uuid_cases():
    assert is_uuid("550e8400-e29b-41d4-a716-446655440000") is True
    assert is_uuid("550E8400-E29B-41D4-A716-446655440000") is True
    assert is_uuid("not-a-uuid") is False
    assert is_uuid("") is False
    assert is_uuid("550e8400e29b41d4a716446655440000") is False


def test_is_uuid_version_check():
    v4 = uuid4()
    assert is_uuid(v4, version=4) is True
    assert is_uuid(v4, version=5) is False


def test_ulid_format():
    value = ulid(now_ms=1700000000000)
    assert len(value) == 26
    assert value[:10] == ulid(now_ms=1700000000000)[:10]


def test_ulid_timestamp_roundtrip():
    ms = 1700000000000
    value = ulid(now_ms=ms)
    assert ulid_timestamp(value) == ms


def test_ulid_timestamp_invalid():
    for bad in ["", "short", "ZZZZZZZZZZZZZZZZZZZZZZZZZZ"]:
        try:
            ulid_timestamp(bad)
            assert False, "expected ValueError"
        except ValueError:
            pass


def test_ulid_monotonic():
    a = ulid(now_ms=1000)
    b = ulid(now_ms=2000)
    assert ulid_monotonic_check(a, b) is True
    assert ulid_monotonic_check(b, a) is False


def test_ulid_timestamp_range():
    try:
        ulid(now_ms=-1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_short_id():
    value = short_id(10)
    assert len(value) == 10
    assert short_id(0) if False else True
    try:
        short_id(0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_short_id_alphabet():
    value = short_id(20, alphabet="AB")
    assert set(value) <= {"A", "B"}


def test_parse_uuid_invalid():
    try:
        parse_uuid_parts("nope")
        assert False, "expected ValueError"
    except ValueError:
        pass
