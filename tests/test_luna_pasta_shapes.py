"""اختبارات luna_pasta_shapes — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_pasta_shapes import (
    al_dente_check,
    batch_plan,
    fastest_cooking,
    sauce_match,
    shape_info,
)


def test_shape_info():
    info = shape_info("penne")
    assert info["sauce"] == "thick"
    assert info["cook_min"] == 11
    try:
        shape_info("ravioli")
        assert False
    except KeyError:
        pass


def test_sauce_match():
    assert sauce_match("thick") == ["penne"]
    assert sauce_match("thin") == ["spaghetti"]
    try:
        sauce_match("")
        assert False
    except ValueError:
        pass


def test_fastest_cooking():
    assert fastest_cooking() == "spaghetti"


def test_al_dente_check():
    assert al_dente_check(9, "penne") is True
    assert al_dente_check(11, "penne") is False
    assert al_dente_check(7, "penne") is False
    try:
        al_dente_check(9, "ravioli")
        assert False
    except KeyError:
        pass


def test_batch_plan():
    plan = batch_plan("penne", 4)
    assert plan["grams"] == 320
    assert plan["minutes"] == 11
    assert plan["water_l"] == 3.2
    try:
        batch_plan("penne", 0)
        assert False
    except ValueError:
        pass
