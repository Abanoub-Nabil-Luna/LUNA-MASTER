"""اختبارات جرد الملفات: تعيار مسارات، تحقق إدخالات، وفرق حتمي."""

import pytest

from modules.core.luna_inventory_diff import (
    Inventory,
    InventoryError,
    build_inventory,
    canonical_path,
    diff_inventories,
    render_diff,
)


def _entry(path="docs/readme.md", digest=None, size=100, **overrides):
    data = {"path": path, "digest": digest or ("a" * 64), "size": size}
    data.update(overrides)
    return data


# -- تعيار المسارات -----------------------------------------------------------

def test_canonical_path_normalizes_and_rejects():
    assert canonical_path("docs\\readme.md") == "docs/readme.md"
    assert canonical_path("a/./b/") == "a/b"
    cases = [
        ("", "path_invalid"),
        ("/absolute/path", "path_absolute"),
        ("C:/temp/x", "path_absolute"),
        ("a/../../b", "path_escapes_root"),
        ("x" * 401, "path_too_long"),
    ]
    for raw, expected in cases:
        with pytest.raises(InventoryError) as err:
            canonical_path(raw)
        assert err.value.code == expected


# -- بناء الجرد ----------------------------------------------------------------

def test_build_inventory_sorted_and_duplicate_rejected():
    inventory = build_inventory([_entry(path="b.txt"), _entry(path="a.txt")])
    assert [entry.path for entry in inventory.entries] == ["a.txt", "b.txt"]
    with pytest.raises(InventoryError) as err:
        build_inventory([_entry(path="same.txt"), _entry(path="same.txt")])
    assert err.value.code == "path_duplicate"


def test_entry_validation_codes():
    cases = [
        (_entry(digest="short"), "digest_invalid"),
        (_entry(size=-1), "size_invalid"),
        (_entry(mtime_ms=-5), "mtime_invalid"),
        ("nope", "entry_not_object"),
    ]
    for data, expected in cases:
        with pytest.raises(InventoryError) as err:
            build_inventory([data])
        assert err.value.code == expected


def test_build_rejects_non_list_and_cap():
    with pytest.raises(InventoryError) as wrong_type:
        build_inventory("nope")  # type: ignore[arg-type]
    assert wrong_type.value.code == "items_invalid"
    many = [_entry(path="f{}.txt".format(index)) for index in range(5001)]
    with pytest.raises(InventoryError) as too_many:
        build_inventory(many)
    assert too_many.value.code == "too_many_files"


# -- الفرق ---------------------------------------------------------------------

def test_diff_added_removed_changed_unchanged():
    old = build_inventory([
        _entry(path="keep.txt", size=100),
        _entry(path="gone.txt", size=50),
        _entry(path="same.txt", size=30),
    ])
    new = build_inventory([
        _entry(path="keep.txt", digest="b" * 64, size=180),   # تغير المحتوى والحجم
        _entry(path="fresh.txt", size=10),
        _entry(path="same.txt", size=30),
    ])
    diff = diff_inventories(old, new)
    assert diff.added == ("fresh.txt",)
    assert diff.removed == ("gone.txt",)
    assert diff.changed == ("keep.txt",)
    assert diff.unchanged_count == 1
    assert diff.total_size_delta == 80


def test_diff_same_digest_different_size_flags_change():
    old = build_inventory([_entry(path="odd.txt", size=100)])
    new = build_inventory([_entry(path="odd.txt", size=120)])  # نفس البصمة الافتراضية
    diff = diff_inventories(old, new)
    assert diff.changed == ("odd.txt",)
    assert diff.total_size_delta == 20


def test_diff_identical_inventories_all_unchanged():
    inv = build_inventory([_entry(path="a.txt"), _entry(path="b.txt", size=7)])
    diff = diff_inventories(inv, inv)
    assert diff.unchanged_count == 2
    assert diff.total_size_delta == 0
    assert diff.rollups == ()


def test_diff_rejects_wrong_type():
    with pytest.raises(InventoryError) as err:
        diff_inventories("nope", build_inventory([]))  # type: ignore[arg-type]
    assert err.value.code == "inventory_invalid"


# -- العرض الحتمي -------------------------------------------------------------

def test_render_diff_deterministic_arabic():
    old = build_inventory([_entry(path="gone.txt"), _entry(path="dir/x.txt", size=40)])
    new = build_inventory([_entry(path="dir/x.txt", digest="c" * 64, size=60), _entry(path="new.txt")])
    diff = diff_inventories(old, new)
    once = render_diff(diff)
    assert once == render_diff(diff)
    assert once.startswith("فرق الجرد — أضيف: 1 | حُذف: 1 | تغيّر: 1 | سليم: 0 | فارق الحجم: 20")
    assert "+ new.txt" in once and "- gone.txt" in once and "~ dir/x.txt" in once
    with pytest.raises(InventoryError):
        render_diff("nope")  # type: ignore[arg-type]
