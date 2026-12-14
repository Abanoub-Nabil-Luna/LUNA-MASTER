# -*- coding: utf-8 -*-
"""اختبارات أدوات فهرس المحادثات في CapabilityRuntime — قراءة/ربط/فك/آخر قرار."""
import json

import pytest

from luna_capability_runtime import CapabilityRuntime


@pytest.fixture()
def runtime():
    return CapabilityRuntime()


def _specs(runtime):
    return {spec["name"]: spec for spec in runtime.tool_specs()
            if spec["name"] in {
                "search_related_conversations", "conversation_links",
                "latest_conversation_decision", "link_conversations",
                "unlink_conversations", "register_conversation_index",
            }}


def test_conversation_graph_specs_registered(runtime):
    specs = _specs(runtime)
    assert set(specs) == {
        "search_related_conversations", "conversation_links",
        "latest_conversation_decision", "link_conversations",
        "unlink_conversations", "register_conversation_index",
    }
    for name in ("link_conversations", "unlink_conversations", "register_conversation_index"):
        assert specs[name]["always_confirm"] is True
    for name in ("search_related_conversations", "conversation_links",
                 "latest_conversation_decision"):
        assert specs[name]["risk"] == "read"
        assert specs[name]["always_confirm"] is False


def test_register_link_search_roundtrip(runtime, tmp_path):
    specs = _specs(runtime)
    register = specs["register_conversation_index"]["fn"]
    link = specs["link_conversations"]["fn"]
    search = specs["search_related_conversations"]["fn"]
    links = specs["conversation_links"]["fn"]

    register({"conversation_id": "conv_c1_test", "title": "خطة ترحيل قاعدة البيانات"})
    register({"conversation_id": "conv_c2_test", "title": "متابعة ترحيل قاعدة البيانات",
              "project_id": "p9"})
    row = json.loads(link({"source": "conv_c2_test", "target": "conv_c1_test", "relation": "continues",
                           "evidence": "نفس الموضوع"}))
    assert row["relation"] == "continues"
    found = json.loads(search({"query": "ترحيل قاعدة البيانات", "limit": 5}))
    ids = {item["conversation_id"] for item in found}
    assert {"conv_c1_test", "conv_c2_test"} <= ids
    edges = json.loads(links({"conversation_id": "conv_c2_test"}))
    assert any(e["relation"] == "continues" and e["other"] == "conv_c1_test" for e in edges)


def test_link_rejects_unknown_relation(runtime):
    specs = _specs(runtime)
    link = specs["link_conversations"]["fn"]
    with pytest.raises(ValueError, match="نوع العلاقة غير معروف"):
        link({"source": "a", "target": "b", "relation": "made_up_relation"})


def test_unlink_removes_only_matching_triple(runtime):
    specs = _specs(runtime)
    register = specs["register_conversation_index"]["fn"]
    link = specs["link_conversations"]["fn"]
    unlink = specs["unlink_conversations"]["fn"]
    links = specs["conversation_links"]["fn"]

    for cid in ("conv_x1_test", "conv_x2_test", "conv_x3_test"):
        register({"conversation_id": cid, "title": f"محادثة {cid}"})
    link({"source": "conv_x1_test", "target": "conv_x2_test", "relation": "same_topic"})
    link({"source": "conv_x1_test", "target": "conv_x3_test", "relation": "same_topic"})
    assert json.loads(unlink({"source": "conv_x1_test", "target": "conv_x2_test",
                              "relation": "same_topic"}))["changed"] is True
    edges = json.loads(links({"conversation_id": "conv_x1_test"}))
    assert [e["other"] for e in edges] == ["conv_x3_test"]
    assert json.loads(unlink({"source": "conv_x1_test", "target": "conv_x2_test",
                              "relation": "same_topic"}))["changed"] is False


def test_latest_decision_reports_chain(runtime):
    specs = _specs(runtime)
    register = specs["register_conversation_index"]["fn"]
    link = specs["link_conversations"]["fn"]
    latest = specs["latest_conversation_decision"]["fn"]

    for cid in ("conv_old_test", "conv_new_test"):
        register({"conversation_id": cid, "title": f"قرار {cid}"})
    link({"source": "conv_new_test", "target": "conv_old_test", "relation": "supersedes"})
    row = json.loads(latest({"conversation_id": "conv_old_test"}))
    assert row["latest"] == "conv_new_test"
    assert row["is_latest"] is False
    row = json.loads(latest({"conversation_id": "conv_new_test"}))
    assert row["is_latest"] is True
