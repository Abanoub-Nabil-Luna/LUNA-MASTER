"""اختبارات luna_metric_prefix — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_metric_prefix import (
    convert,
    human_readable,
    label_with_prefix,
    prefix_factor,
)


def test_prefix_factor():
    assert prefix_factor("kilo") == 1000.0
    assert prefix_factor("base") == 1.0
    assert prefix_factor("milli") == 0.001
    try:
        prefix_factor("giga")
        assert False
    except KeyError:
        pass


def test_convert():
    assert convert(1, "kilo", "base") == 1000.0
    assert convert(5000, "base", "kilo") == 5.0
    assert convert(1, "milli", "micro") == 1000.0
    try:
        convert(1, "giga", "base")
        assert False
    except KeyError:
        pass


def test_human_readable():
    assert human_readable(0) == (0.0, "base")
    magnitude, prefix = human_readable(1500)
    assert (magnitude, prefix) == (1.5, "kilo")
    magnitude, prefix = human_readable(0.5)
    assert (magnitude, prefix) == (500.0, "milli")


def test_label_with_prefix():
    assert label_with_prefix(1500, "m") == "1.5 km"
    assert label_with_prefix(5, "m") == "5.0 m"
