"""اختبارات luna_herb_substitutes — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_herb_substitutes import (
    dry_to_fresh,
    fresh_to_dry,
    substitute,
    swap_chain,
)


def test_substitute():
    assert substitute("basil") == ["oregano", "thyme"]
    assert substitute("cilantro") == ["parsley"]
    try:
        substitute("lavender")
        assert False
    except KeyError:
        pass


def test_fresh_to_dry():
    assert fresh_to_dry(9) == 3.0
    assert fresh_to_dry(0) == 0.0
    try:
        fresh_to_dry(-1)
        assert False
    except ValueError:
        pass


def test_dry_to_fresh():
    assert dry_to_fresh(3) == 9.0
    assert dry_to_fresh(0) == 0.0
    assert dry_to_fresh(0.5) == 1.5


def test_swap_chain():
    assert swap_chain("basil") == ["basil", "oregano", "thyme"]
    assert swap_chain("basil", 1) == ["basil", "oregano"]
    assert swap_chain("mint") == ["mint", "basil", "oregano"]
    try:
        swap_chain("sage")
        assert False
    except KeyError:
        pass
    try:
        swap_chain("basil", 0)
        assert False
    except ValueError:
        pass
