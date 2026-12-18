"""اختبارات luna_recipe_favorites — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_recipe_favorites import (
    add_favorite,
    favorites_count,
    remove_favorite,
    set_rating,
    top_rated,
)


def test_add_favorite():
    favorites = []
    add_favorite(favorites, "grill", 4.5)
    assert favorites_count(favorites) == 1
    try:
        add_favorite(favorites, "grill")
        assert False
    except ValueError:
        pass
    try:
        add_favorite(favorites, "soup", 6)
        assert False
    except ValueError:
        pass


def test_set_rating():
    favorites = [{"recipe": "grill", "rating": None}]
    set_rating(favorites, "grill", 5)
    assert favorites[0]["rating"] == 5.0
    try:
        set_rating(favorites, "soup", 3)
        assert False
    except KeyError:
        pass
    try:
        set_rating(favorites, "grill", -1)
        assert False
    except ValueError:
        pass


def test_top_rated():
    favorites = [
        {"recipe": "grill", "rating": 4.0},
        {"recipe": "soup", "rating": 5.0},
        {"recipe": "salad", "rating": None},
        {"recipe": "rice", "rating": 3.0},
    ]
    assert top_rated(favorites) == ["soup", "grill", "rice"]
    assert top_rated(favorites, 1) == ["soup"]
    try:
        top_rated(favorites, 0)
        assert False
    except ValueError:
        pass


def test_remove_favorite():
    favorites = [{"recipe": "grill", "rating": 4.0}]
    assert remove_favorite(favorites, "grill") is True
    assert favorites == []
    assert remove_favorite(favorites, "grill") is False


def test_favorites_count():
    assert favorites_count([]) == 0
    assert favorites_count([{"recipe": "x", "rating": None}]) == 1
