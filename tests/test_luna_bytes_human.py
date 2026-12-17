"""اختبارات luna_bytes_human — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_bytes_human import (
    humanize_bin,
    humanize_dec,
    parse_human,
    pct,
    rate_per_second,
)


def test_humanize_dec_bytes():
    assert humanize_dec(500) == "500 B"
    assert humanize_dec(0) == "0 B"


def test_humanize_dec_kb():
    assert humanize_dec(1500) == "1.50 KB"
    assert humanize_dec(1000) == "1.00 KB"


def test_humanize_dec_units():
    assert humanize_dec(1500000).endswith("MB")
    assert humanize_dec(2_500_000_000).endswith("GB")


def test_humanize_bin():
    assert humanize_bin(500) == "500 B"
    assert humanize_bin(2048) == "2.00 KiB"
    assert humanize_bin(1024 * 1024).endswith("MiB")


def test_humanize_negative():
    for fn in (humanize_dec, humanize_bin):
        try:
            fn(-1)
            assert False, "expected ValueError"
        except ValueError:
            pass


def test_parse_human_plain():
    assert parse_human("123") == 123
    assert parse_human("12.9") == 12


def test_parse_human_units():
    assert parse_human("1 KB") == 1000
    assert parse_human("1 KiB") == 1024
    assert parse_human("1.5 MB") == 1500000
    assert parse_human("2GB") == 2000000000


def test_parse_human_bad():
    for bad in ["", "abc", "x KB"]:
        try:
            parse_human(bad)
            assert False, "expected ValueError for " + bad
        except ValueError:
            pass


def test_parse_human_roundtrip():
    for value in (500, 1500, 2_500_000):
        text = humanize_dec(value)
        back = parse_human(text)
        assert abs(back - value) / value < 0.01


def test_rate_per_second():
    out = rate_per_second(1_500_000, 1)
    assert out.endswith("/s")
    assert "1.50" in out


def test_rate_zero_seconds():
    try:
        rate_per_second(100, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_pct():
    assert pct(50, 200) == "25.0%"
    assert pct(300, 200) == "100.0%"


def test_pct_bad_total():
    try:
        pct(1, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass
