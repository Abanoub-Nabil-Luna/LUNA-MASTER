"""اختبارات luna_weighted_random — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_weighted_random import (
    cumulative_weights,
    distribution,
    pick_with_probabilities,
    seeded_shuffle,
    validate_weights,
    weighted_choice,
    weighted_sample,
    weighted_shuffle,
)


def test_validate_weights_ok():
    assert validate_weights(["a"], [1]) == 1.0


def test_validate_length_mismatch():
    try:
        validate_weights(["a", "b"], [1])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_validate_negative():
    try:
        validate_weights(["a"], [-1])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_validate_zero_total():
    try:
        validate_weights(["a"], [0])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_weighted_choice_deterministic_rng():
    class FixedRng:
        def __call__(self):
            return 0.9

    assert weighted_choice(["a", "b"], [9, 1], FixedRng()) == "a"

    class MidRng:
        def __call__(self):
            return 0.5

    assert weighted_choice(["a", "b"], [1, 1], MidRng()) == "b"


def test_weighted_choice_zero_weight_never():
    class OneRng:
        def __call__(self):
            return 0.999999

    assert weighted_choice(["a", "b"], [1, 0], OneRng()) == "a"


def test_weighted_sample_without_replacement():
    out = weighted_sample(["a", "b", "c"], [1, 1, 1], 2, seed=1)
    assert len(out) == 2
    assert len(set(out)) == 2


def test_weighted_sample_k_exceeds():
    try:
        weighted_sample(["a"], [1], 3)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_cumulative_weights():
    assert cumulative_weights([1, 1]) == [0.5, 1.0]
    assert cumulative_weights([1, 3]) == [0.25, 1.0]


def test_cumulative_bad_total():
    try:
        cumulative_weights([0, 0])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_distribution_close_to_expected():
    dist = distribution(["a", "b"], [1, 3], trials=5000, seed=9)
    assert abs(dist["a"] - 0.25) < 0.05
    assert abs(dist["b"] - 0.75) < 0.05


def test_weighted_shuffle_contains_all():
    out = weighted_shuffle(["a", "b", "c"], [1, 2, 3], seed=5)
    assert sorted(out) == ["a", "b", "c"]


def test_weighted_shuffle_deterministic():
    a = weighted_shuffle(["a", "b", "c"], [1, 2, 3], seed=5)
    b = weighted_shuffle(["a", "b", "c"], [1, 2, 3], seed=5)
    assert a == b


def test_seeded_shuffle():
    a = seeded_shuffle(list(range(20)), seed=3)
    b = seeded_shuffle(list(range(20)), seed=3)
    assert a == b
    assert sorted(a) == list(range(20))


def test_pick_with_probabilities():
    class ZeroRng:
        def __call__(self):
            return 0.0

    assert pick_with_probabilities([("x", 0.7), ("y", 0.3)], ZeroRng()) == "x"


def test_pick_probs_must_sum_to_one():
    try:
        pick_with_probabilities([("x", 0.5), ("y", 0.6)])
        assert False, "expected ValueError"
    except ValueError:
        pass
