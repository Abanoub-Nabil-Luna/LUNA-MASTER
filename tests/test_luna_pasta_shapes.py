"""اختبارات luna_pasta_shapes — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_pasta_shapes import (
    al_dente,
    cook_time,
    is_valid_shape,
    recommended_sauce,
    shapes_for_sauce,
)


def test_is_valid_shape():
    assert is_valid_shape("penne") is True
    assert is_valid_shape("macaroni") is False
    assert "spaghetti" in SHAPES


def test_cook_time():
    assert cook_time("spaghetti") == 9
    assert cook_time("rigatoni") == 12
    try:
        cook_time("noodles")
        assert False
    except KeyError:
        pass


def test_recommended_sauce():
    assert recommended_sauce("spaghetti") == "thin"
    assert recommended_sauce("penne") == "chunky"
    assert recommended_sauce("farfalle") == "creamy"
    try:
        recommended_sauce("macaroni")
        assert False
    except KeyError:
        pass


def test_shapes_for_sauce():
    assert shapes_for_sauce("chunky") == ["fusilli", "penne", "rigatoni"]
    assert shapes_for_sauce("thin") == ["linguine", "spaghetti"]
    try:
        shapes_for_sauce("spicy")
        assert False
    except ValueError:
        pass


def test_al_dente():
    assert al_dente("spaghetti") == 8
    assert al_dente("rigatoni") == 11
