# -*- coding: utf-8 -*-
"""اختبارات فهرس المرفقات — pytest محلي خالص."""

import pytest

from modules.core.loky_link_attachment_index import (
    AttachmentIndexError,
    add_attachment,
    by_conversation,
    kind_from_name,
    remove_attachment,
    total_bytes,
)


def test_kind_from_name():
    assert kind_from_name("photo.JPG") == "image"
    assert kind_from_name("doc.pdf") == "file"
    assert kind_from_name("voice.ogg") == "audio"
    assert kind_from_name("noext") is None
    assert kind_from_name("weird.xyz") is None
    assert kind_from_name("end.") is None


def test_add_and_lookup():
    idx = []
    e = add_attachment(idx, "a1", "pic.png", 1024, "c1")
    assert e["kind"] == "image"
    assert by_conversation(idx, "c1")[0]["id"] == "a1"
    assert by_conversation(idx, "c2") == []


def test_validation_errors():
    idx = []
    with pytest.raises(AttachmentIndexError):
        add_attachment(idx, "", "pic.png", 10, "c1")
    with pytest.raises(AttachmentIndexError):
        add_attachment(idx, "a", "virus.exe", 10, "c1")
    with pytest.raises(AttachmentIndexError):
        add_attachment(idx, "a", "pic.png", 0, "c1")
    with pytest.raises(AttachmentIndexError):
        add_attachment(idx, "a", "pic.png", -5, "c1")
    assert idx == []


def test_totals_and_remove():
    idx = []
    add_attachment(idx, "a", "p.jpg", 100, "c1")
    add_attachment(idx, "b", "v.ogg", 50, "c1")
    add_attachment(idx, "c", "d.pdf", 200, "c2")
    assert total_bytes(idx) == 350
    assert total_bytes(idx, "image") == 100
    assert total_bytes(idx, "audio") == 50
    assert remove_attachment(idx, "b") is True
    assert remove_attachment(idx, "b") is False
    assert total_bytes(idx) == 300
