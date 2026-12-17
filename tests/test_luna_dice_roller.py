"""اختبارات luna_dice_roller — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_dice_roller import (
    coin_flip,
    distribution,
    d20,
    expected_value,
    keep_highest,
    roll_dice,
    roll_expression,
    roll_sum,
)


def test_roll_dice_range():
    rolls = roll_dice(6, 50, seed=7)
    assert len(rolls) == 50
    assert all(1 <= r <= 6 for r in rolls)


def test_roll_dice_bounds():
    try:
        roll_dice(1)
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        roll_dice(6, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        roll_dice(6, 200)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_roll_deterministic_seed():
    assert roll_dice(6, 5, seed=11) == roll_dice(6, 5, seed=11)


def test_roll_sum():
    assert roll_sum(6, 2, seed=3) == sum(roll_dice(6, 2, seed=3))


def test_roll_expression_basic():
    result = roll_expression("2d6+3", seed=5)
    assert result["total"] == sum(result["rolls"]) + 3
    assert len(result["rolls"]) == 2


def test_roll_expression_d20():
    result = roll_expression("d20", seed=1)
    assert result["rolls"] == [roll_dice(20, 1, seed=1)[0]]


def test_roll_expression_invalid():
    for bad in ["d", "2d", "2x6", "d6x"]:
        try:
            roll_expression(bad)
            assert False, "expected ValueError for " + bad
        except ValueError:
            pass


def test_d20_styles():
    plain = d20(seed=4)
    assert 1 <= plain <= 20
    adv = d20("advantage", seed=4)
    rolls = roll_dice(20, 2, seed=4)
    assert adv == max(rolls)
    dis = d20("disadvantage", seed=4)
    assert dis == min(rolls)


def test_d20_unknown_style():
    try:
        d20("chaos")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_coin_flip():
    flips = coin_flip(10, seed=2)
    assert len(flips) == 10
    assert set(flips) <= {"صورة", "كتابة"}


def test_distribution_sums_and_bias():
    dist = distribution(6, trials=6000, seed=9)
    assert abs(sum(dist.values()) - 1.0) < 0.001
    assert all(0.13 < p < 0.20 for p in dist.values())


def test_distribution_bad_sides():
    try:
        distribution(1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_expected_value():
    assert expected_value(6, 1) == 3.5
    assert expected_value(6, 2) == 7.0


def test_keep_highest():
    result = keep_highest(6, 4, 3, seed=8)
    assert result["total"] == sum(result["kept"])
    assert len(result["kept"]) == 3
    assert result["kept"] == sorted(result["rolls"], reverse=True)[:3]
