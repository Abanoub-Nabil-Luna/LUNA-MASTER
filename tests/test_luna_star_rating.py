"""اختبارات luna_star_rating — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_star_rating import (
        average_rating,
        badge_label,
        clamp_score,
        rating_histogram,
        render_stars,
        weighted_rating,
)


def test_render_full():
        assert render_stars(5) == "\u2605\u2605\u2605\u2605\u2605"
        assert render_stars(0) == "\u2606\u2606\u2606\u2606\u2606"


def test_render_half():
        assert render_stars(2.5) == "\u2605\u2605\u00bd\u2606\u2606"
        assert render_stars(3.7) == "\u2605\u2605\u2605\u00bd\u2606"


def test_render_bad():
        try:
                render_stars(6)
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_clamp():
        assert clamp_score(7) == 5
        assert clamp_score(-1) == 0
        assert clamp_score(3.5) == 3.5


def test_average_rating():
        assert average_rating([4, 5, 3]) == 4.0
        assert average_rating([4, 5]) == 4.6


def test_average_empty():
        try:
                average_rating([])
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_histogram():
        out = rating_histogram([1, 2, 2, 5])
        assert out == {1: 1, 2: 2, 3: 0, 4: 0, 5: 1}


def test_weighted():
        assert weighted_rating([5, 1], [3, 1]) == 4.0


def test_badge():
        assert badge_label(4.8) == "ممتاز"
        assert badge_label(2.0) == "مقبول"
        assert badge_label(0.5) == "ضعيف"
