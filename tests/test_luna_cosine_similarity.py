"""اختبارات luna_cosine_similarity — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_cosine_similarity import (
        cosine_distance,
        cosine_similarity,
        dot_product,
        most_similar,
        norm,
        similarity_matrix,
)


def test_dot_product():
        assert dot_product([1, 2], [3, 4]) == 11


def test_dot_product_bad():
        try:
                dot_product([1], [1, 2])
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_norm():
        assert norm([3, 4]) == 5.0
        assert norm([0, 0]) == 0.0


def test_cosine_identical():
        assert cosine_similarity([1, 2, 3], [1, 2, 3]) == 1.0


def test_cosine_opposite():
        assert abs(cosine_similarity([1, 0], [-1, 0]) + 1.0) < 1e-12


def test_cosine_orthogonal():
        assert abs(cosine_similarity([1, 0], [0, 1])) < 1e-12


def test_cosine_zero_vector():
        try:
                cosine_similarity([0, 0], [1, 1])
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_cosine_distance():
        assert abs(cosine_distance([1, 0], [0, 1]) - 1.0) < 1e-12


def test_most_similar():
        out = most_similar([1, 0], [("a", [1, 0.1]), ("b", [0, 1])])
        assert out[0][0] == "a"


def test_similarity_matrix():
        matrix = similarity_matrix([[1, 0], [0, 1], [1, 1]])
        assert matrix[0][0] == 1.0
        assert matrix[0][1] == matrix[1][0]
        assert abs(matrix[0][2] - 0.707107) < 1e-5
