# -*- coding: utf-8 -*-
"""اختبارات مقاييس المحادثات — pytest محلي خالص."""

import pytest

from modules.core.loky_link_conversation_metrics import (
    ConversationMetrics,
    ConversationMetricsError,
)


def test_record_and_snapshot():
    m = ConversationMetrics()
    m.record_message("c1", 10, 100)
    m.record_message("c1", 20, 200)
    m.record_attachment("c1", 250)
    s = m.snapshot("c1")
    assert s["messages"] == 2
    assert s["attachments"] == 1
    assert s["avg_len"] == 15
    assert s["last_ts"] == 250


def test_empty_and_validation():
    m = ConversationMetrics()
    s = m.snapshot("fresh")
    assert s["messages"] == 0 and s["avg_len"] == 0
    with pytest.raises(ConversationMetricsError):
        m.record_message("", 5, 1)
    with pytest.raises(ConversationMetricsError):
        m.record_message("x" * 65, 5, 1)
    with pytest.raises(ConversationMetricsError):
        m.record_message("c1", -1, 1)
    with pytest.raises(ConversationMetricsError):
        m.record_message("c1", "خمسة", 1)


def test_most_active_and_reset():
    m = ConversationMetrics()
    m.record_message("a", 5, 1); m.record_message("a", 5, 2); m.record_message("a", 5, 3)
    m.record_message("b", 5, 1); m.record_message("b", 5, 2)
    m.record_attachment("b", 3)
    m.record_message("c", 5, 1)
    assert m.most_active(2) == ["a", "b"]
    assert m.most_active(0) == []
    assert m.count() == 3
    assert m.reset("c") is True
    assert m.reset("c") is False
    assert m.count() == 2
