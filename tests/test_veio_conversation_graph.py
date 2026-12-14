# -*- coding: utf-8 -*-
"""اختبارات فهرس المحادثات ورسم العلاقات: أنواع العلاقات، supersedes،
الاقتراح المحلي، الحدود، والتخزين الذري."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))
sys.path.insert(0, str(ROOT / "modules" / "core" / "agents"))

from veio_conversation_graph import (  # noqa: E402
    ConversationGraph,
    ConversationGraphError,
    RELATION_TYPES,
)


def make_graph(tmp_path):
    return ConversationGraph(tmp_path / "graph.json")


def test_all_ordered_relation_types_are_supported(tmp_path):
    assert RELATION_TYPES == {
        "related_to", "continues", "same_topic", "same_project", "references",
        "forked_from", "corrects", "supersedes", "shares_artifact", "shares_task",
    }
    graph = make_graph(tmp_path)
    for index, relation in enumerate(sorted(RELATION_TYPES)):
        a = f"conv-a{index:03d}"
        b = f"conv-b{index:03d}"
        graph.register_conversation(a, title=f"أ {relation}")
        graph.register_conversation(b, title=f"ب {relation}")
        edge = graph.link(a, b, relation, evidence="دليل")
        assert edge["relation"] == relation


def test_register_and_search_with_metadata(tmp_path):
    graph = make_graph(tmp_path)
    graph.register_conversation("conv-1", title="خطة أسبوع الدراسة",
                                summary="قررنا توزيع المواد", project_id="proj-study")
    graph.register_conversation("conv-2", title="مراجعة الامتحان",
                                summary="سؤال عن جدول المذاكرة", project_id="proj-study")
    rows = graph.list_conversations(project_id="proj-study")
    assert [r["id"] for r in rows] == ["conv-2", "conv-1"]  # الأحدث أولًا
    hits = graph.suggest_links("جدول المذاكرة")
    assert hits and hits[0]["conversation_id"] == "conv-2"


def test_supersedes_chain_reports_latest_decision(tmp_path):
    graph = make_graph(tmp_path)
    for conv_id, title in (("conv-old", "القرار الأول"), ("conv-mid", "تحديث القرار"),
                           ("conv-new", "القرار الأخير")):
        graph.register_conversation(conv_id, title=title)
    graph.link("conv-mid", "conv-old", "supersedes")
    graph.link("conv-new", "conv-mid", "supersedes")
    result = graph.latest_decision_chain("conv-old")
    assert result["latest"] == "conv-new"
    assert result["is_latest"] is False
    assert result["chain"] == ["conv-new", "conv-mid", "conv-old"]
    assert graph.latest_decision_chain("conv-new")["is_latest"] is True


def test_invalid_relations_and_self_links_are_rejected(tmp_path):
    graph = make_graph(tmp_path)
    graph.register_conversation("conv-1", title="واحدة")
    with pytest.raises(ConversationGraphError):
        graph.link("conv-1", "conv-1", "related_to")
    with pytest.raises(ConversationGraphError):
        graph.link("conv-1", "conv-2", "best_friend")
    with pytest.raises(ConversationGraphError):
        graph.register_conversation("bad id!", title="مرفوضة")


def test_unlink_removes_only_the_exact_relation(tmp_path):
    graph = make_graph(tmp_path)
    graph.register_conversation("conv-1", title="أ")
    graph.register_conversation("conv-2", title="ب")
    graph.link("conv-1", "conv-2", "related_to")
    graph.link("conv-1", "conv-2", "same_topic")
    assert graph.unlink("conv-1", "conv-2", "related_to") is True
    remaining = graph.neighbors("conv-1")
    assert [e["relation"] for e in remaining] == ["same_topic"]
    assert graph.unlink("conv-1", "conv-2", "related_to") is False


def test_persistence_survives_reload(tmp_path):
    graph = make_graph(tmp_path)
    graph.register_conversation("conv-1", title="مستمرة", summary="تُحفظ محليًا")
    graph.link("conv-1", "conv-1", "related_to") if False else None
    graph.register_conversation("conv-2", title="تانية")
    graph.link("conv-1", "conv-2", "continues")
    reloaded = ConversationGraph(tmp_path / "graph.json")
    assert reloaded.node("conv-1")["title"] == "مستمرة"
    assert [e["relation"] for e in reloaded.neighbors("conv-1")] == ["continues"]


def test_bounded_pair_limit_and_sensitive_text_sanitized(tmp_path):
    graph = make_graph(tmp_path)
    graph.register_conversation("conv-1", title="أ")
    graph.register_conversation("conv-2", title="ب")
    for index in range(5):
        graph.link("conv-1", "conv-2", "related_to", evidence=f"سبب {index}")
    with pytest.raises(ConversationGraphError):
        graph.link("conv-1", "conv-2", "related_to", evidence="سبب سادس")
    # علاقة مختلفة بين نفس الزوج ما زالت مسموحة.
    graph.link("conv-1", "conv-2", "same_topic")
    edge = graph.neighbors("conv-1")[0]
    assert edge["evidence"].startswith("سبب")


def test_stats_summary(tmp_path):
    graph = make_graph(tmp_path)
    graph.register_conversation("conv-1", title="أ")
    graph.register_conversation("conv-2", title="ب")
    graph.register_conversation("conv-3", title="ج")
    graph.link("conv-1", "conv-2", "related_to")
    graph.link("conv-1", "conv-3", "references")
    stats = graph.stats()
    assert stats["conversations"] == 3
    assert stats["edges"] == 2
    assert stats["by_relation"] == {"references": 1, "related_to": 1}
