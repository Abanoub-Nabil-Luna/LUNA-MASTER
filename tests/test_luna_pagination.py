"""اختبارات ترقيم الصفحات: أعداد دقيقة، فهارس صادقة، وأعلام تنقل."""

import pytest

from modules.core.luna_pagination import (
    PaginationError,
    page_count,
    page_labels,
    paginate,
)


# -- العدّ --------------------------------------------------------------------

def test_page_count_exact():
    assert page_count(0, 10) == 0
    assert page_count(1, 10) == 1
    assert page_count(10, 10) == 1
    assert page_count(11, 10) == 2
    assert page_count(99, 10) == 10
    with pytest.raises(PaginationError) as zero_size:
        page_count(10, 0)
    assert zero_size.value.code == "size_invalid"
    with pytest.raises(PaginationError) as negative:
        page_count(-1, 10)
    assert negative.value.code == "total_invalid"


# -- الاقتطاع -----------------------------------------------------------------

def test_paginate_slices_with_true_indices():
    items = list(range(25))
    page3 = paginate(items, page=3, size=10)
    assert page3.items == (20, 21, 22, 23, 24)      # صفحة جزئية واضحة
    assert page3.start_index == 20 and page3.end_index == 25
    assert page3.total_pages == 3
    assert page3.has_previous and not page3.has_next
    page1 = paginate(items, page=1, size=10)
    assert not page1.has_previous and page1.has_next
    assert page1.items == (0, 1, 2, 3, 4, 5, 6, 7, 8, 9)


def test_paginate_exact_fit_single_page():
    page = paginate(list(range(5)), page=1, size=5)
    assert page.items == (0, 1, 2, 3, 4)
    assert page.total_pages == 1
    assert not page.has_previous and not page.has_next


def test_paginate_validation_codes():
    items = list(range(10))
    cases = [
        ("nope", 1, 5, "items_invalid"),       # type: ignore[arg-type]
        (items, 0, 5, "page_invalid"),
        (items, 3, 5, "page_out_of_range"),
        (items, 1, 0, "size_invalid"),
    ]
    for list_items, page, size, expected in cases:
        with pytest.raises(PaginationError) as err:
            paginate(list_items, page=page, size=size)
        assert err.value.code == expected


# -- التسميات -----------------------------------------------------------------

def test_page_labels_frame_clipped():
    assert page_labels(1, 10, frame=2) == (1, 2, 3)
    assert page_labels(5, 10, frame=2) == (3, 4, 5, 6, 7)
    assert page_labels(10, 10, frame=2) == (8, 9, 10)
    assert page_labels(4, 4, frame=2) == (2, 3, 4)
    assert page_labels(1, 1) == (1,)
    with pytest.raises(PaginationError) as out_of_range:
        page_labels(11, 10)
    assert out_of_range.value.code == "page_out_of_range"
    with pytest.raises(PaginationError) as bad_frame:
        page_labels(1, 10, frame=99)
    assert bad_frame.value.code == "frame_invalid"
