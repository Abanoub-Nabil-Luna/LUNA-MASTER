# -*- coding: utf-8 -*-
"""اختبارات نموذج الصفحات (luna_pagination_model) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_pagination_model.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_pagination_model", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_total_pages_rounds_up(mod):
    assert mod.total_pages(5, 2) == 3
    assert mod.total_pages(4, 2) == 2


def test_total_pages_empty(mod):
    assert mod.total_pages(0, 10) == 0


def test_total_pages_single_big_page(mod):
    assert mod.total_pages(3, 10) == 1


def test_first_page_slice(mod):
    result = mod.paginate([1, 2, 3, 4, 5], 1, 2)
    assert result["items"] == [1, 2]
    assert result["total_pages"] == 3


def test_last_partial_page(mod):
    result = mod.paginate([1, 2, 3, 4, 5], 3, 2)
    assert result["items"] == [5]


def test_middle_page_slice(mod):
    result = mod.paginate(list(range(10)), 2, 3)
    assert result["items"] == [3, 4, 5]
    assert result["page"] == 2


def test_slice_length_capped(mod):
    result = mod.paginate([1, 2], 1, 10)
    assert len(result["items"]) == 2


def test_reject_page_zero(mod):
    with pytest.raises(mod.PaginationError):
        mod.paginate([1], 0, 1)


def test_reject_page_beyond_range(mod):
    with pytest.raises(mod.PaginationError):
        mod.paginate([1, 2, 3, 4, 5], 4, 2)


def test_reject_zero_page_size(mod):
    with pytest.raises(mod.PaginationError):
        mod.paginate([1], 1, 0)


def test_reject_oversized_page_size(mod):
    with pytest.raises(mod.PaginationError):
        mod.paginate(list(range(300)), 1, 201)


def test_oversize_allowed_with_higher_cap(mod):
    result = mod.paginate(list(range(300)), 1, 250, 300)
    assert len(result["items"]) == 250


def test_reject_empty_items(mod):
    with pytest.raises(mod.PaginationError):
        mod.paginate([], 1, 5)


def test_reject_bool_page(mod):
    with pytest.raises(mod.PaginationError):
        mod.paginate([1], True, 1)


def test_reject_non_list_items(mod):
    with pytest.raises(mod.PaginationError):
        mod.paginate("abc", 1, 1)


def test_error_is_value_error(mod):
    assert issubclass(mod.PaginationError, ValueError)
