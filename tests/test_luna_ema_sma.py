"""اختبارات luna_ema_sma — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_ema_sma import (
        bollinger_bands,
        crossover_points,
        ema,
        sma,
        wma,
)


def test_sma():
        out = sma([1, 2, 3, 4, 5], 2)
        assert out == [1.5, 2.5, 3.5, 4.5]


def test_sma_window_too_big():
        assert sma([1, 2], 5) == []


def test_sma_bad_window():
        try:
                sma([1], 0)
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_ema_constant():
        out = ema([5, 5, 5], 3)
        assert out == [5.0, 5.0, 5.0]


def test_ema_rising():
        out = ema([1, 2, 3], 2)
        assert out[0] == 1.0
        assert out[1] > 1.0


def test_crossover():
        fast = [1, 2, 3, 4]
        slow = [2, 2, 2, 2]
        assert crossover_points(fast, slow) == [1]


def test_wma():
        out = wma([1, 2, 3], 2)
        assert out == [1.66666667, 2.66666667]


def test_bollinger_shape():
        bands = bollinger_bands([1, 2, 3, 4, 5], 3)
        assert len(bands["middle"]) == 3
        assert bands["upper"][0] >= bands["middle"][0] >= bands["lower"][0]
