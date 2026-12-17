# -*- coding: utf-8 -*-
"""اختبارات جرد التخزين — pytest محلي خالص."""

import pytest

from modules.core.loky_link_storage_inventory import (
    StorageInventoryError,
    build_inventory,
    cleanup_suggestions,
    humanize,
    oversize_categories,
    total_bytes,
)

MB = 1024 * 1024


def _rows():
    return [
        {"category": "messages", "bytes": 10 * MB},
        {"category": "attachments", "bytes": 700 * MB},
        {"category": "logs", "bytes": 60 * MB},
        {"category": "backups", "bytes": 30 * MB},
        {"category": "bogus", "bytes": 5 * MB},  # يُهمَل
    ]


def test_build_and_total():
    inv = build_inventory(_rows())
    assert inv["attachments"] == 700 * MB
    assert inv["messages"] == 10 * MB
    assert "bogus" not in inv
    assert total_bytes(inv) == 800 * MB


def test_invalid_rows():
    with pytest.raises(StorageInventoryError):
        build_inventory([{"category": "messages", "bytes": -1}])
    with pytest.raises(StorageInventoryError):
        build_inventory([{"category": "messages", "bytes": "كثير"}])


def test_oversize():
    inv = build_inventory(_rows())
    assert oversize_categories(inv) == ["attachments"]
    assert oversize_categories(inv, share_pct=5) == ["attachments", "logs"]
    assert oversize_categories({}, 0) == []
    with pytest.raises(StorageInventoryError):
        oversize_categories(inv, share_pct=0)


def test_suggestions():
    tips = cleanup_suggestions(build_inventory(_rows()))
    assert any("المرفقات" in t for t in tips)
    assert any("السجلات" in t for t in tips)
    empty_tips = cleanup_suggestions({"messages": 1, "attachments": 0,
                                      "logs": 0, "backups": 0})
    assert empty_tips == ["لا اقتراحات: التخزين ضمن الحدود"]


def test_humanize():
    assert humanize(512) == "512 بايت"
    assert humanize(2 * 1024) == "2.0 كيلوبايت"
    assert humanize(5 * MB) == "5.0 ميغابايت"
    assert humanize(2 * 1024 * MB) == "2.0 غيغابايت"
    with pytest.raises(StorageInventoryError):
        humanize(-1)
