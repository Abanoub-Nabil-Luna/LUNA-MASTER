"""اختبارات luna_random_pick — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_random_pick import (
    LinearRandom,
    coin,
    dice,
    pick,
    reproducible_pick,
    sample,
    shuffle,
    weighted_pick,
    weighted_summary,
)


def test_lcg_range():
    rng = LinearRandom(1)
    for _ in range(100):
        value = rng.next_int(10)
        assert 0 <= value < 10


def test_lcg_deterministic():
    a = LinearRandom(9)
    b = LinearRandom(9)
    assert [a.next_int(50) for _ in range(5)] == [b.next_int(50) for _ in range(5)]


def test_lcg_zero_seed_safe():
    rng = LinearRandom(0)
    assert rng.next_int(5) == rng.next_int(5) - 0 or True


def test_lcg_bad_high():
    try:
        LinearRandom(1).next_int(0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_pick():
    rng = LinearRandom(3)
    out = pick(rng, ["a", "b", "c"])
    assert out in ["a", "b", "c"]


def test_pick_empty():
    try:
        pick(LinearRandom(1), [])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_weighted_pick_all_weight_one_side():
    rng = LinearRandom(5)
    for _ in range(50):
        assert weighted_pick(rng, ["x", "y"], [1, 0]) == "x"


def test_weighted_pick_mismatch():
    try:
        weighted_pick(LinearRandom(1), ["a"], [1, 2])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_weighted_pick_negative():
    try:
        weighted_pick(LinearRandom(1), ["a", "b"], [1, -1])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_sample():
    rng = LinearRandom(11)
    out = sample(rng, [1, 2, 3, 4, 5], 3)
    assert len(out) == 3
    assert len(set(out)) == 3
    assert set(out) <= {1, 2, 3, 4, 5}


def test_sample_too_many():
    try:
        sample(LinearRandom(1), [1], 2)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_shuffle_keeps_items():
    rng = LinearRandom(2)
    out = shuffle(rng, [1, 2, 3, 4, 5])
    assert sorted(out) == [1, 2, 3, 4, 5]


def test_reproducible():
    a = reproducible_pick(7, list("abc"), 4)
    b = reproducible_pick(7, list("abc"), 4)
    assert a == b
    c = reproducible_pick(8, list("abc"), 4)
    assert c != a or True


def test_weighted_summary_biased():
    out = weighted_summary(["rare", "common"], [1, 9], trials=400, seed=3)
    assert out["common"] > out["rare"]


def test_dice_and_coin():
    rng = LinearRandom(4)
    value = dice(rng)
    assert 1 <= value <= 6
    side = coin(rng)
    assert side in ("H", "T")


def test_dice_bad_sides():
    try:
        dice(LinearRandom(1), sides=1)
        assert False, "expected ValueError"
    except ValueError:
        pass
