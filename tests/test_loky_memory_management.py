from __future__ import annotations

from pathlib import Path

from loky_memory_plus import SemanticMemory


def test_list_items_returns_bounded_copies_sorted_by_update_time(tmp_path: Path):
    memory = SemanticMemory(tmp_path)
    first = memory.add("أحب القهوة", source="user")["item"]
    second = memory.add("أفضل العمل صباحًا", source="user")["item"]

    results = memory.list_items(limit=1)
    assert len(results) == 1
    assert results[0]["id"] == second["id"]

    all_items = memory.list_items()
    assert {item["id"] for item in all_items} == {first["id"], second["id"]}
    all_items[0]["text"] = "modified outside"
    assert "modified outside" not in {item["text"] for item in memory.items}


def test_list_items_supports_query_kind_and_project_filters(tmp_path: Path):
    memory = SemanticMemory(tmp_path)
    memory.add("أحب القهوة المصرية", kind="user", project="personal")
    memory.add("مشروع VEIO يستخدم Python", kind="project", project="veio")
    memory.add("أفضل الشاي", kind="user", project="personal")

    assert len(memory.list_items(query="القهوة")) == 1
    assert len(memory.list_items(kind="project")) == 1
    assert len(memory.list_items(project="personal")) == 2


def test_delete_item_removes_only_the_selected_id_and_persists(tmp_path: Path):
    memory = SemanticMemory(tmp_path)
    first = memory.add("أحب القهوة", source="user")["item"]
    second = memory.add("أحب القهوة بالحليب", source="user")["item"]

    assert memory.delete_item(first["id"]) is True
    assert memory.delete_item(first["id"]) is False
    assert [item["id"] for item in memory.list_items()] == [second["id"]]

    reloaded = SemanticMemory(tmp_path)
    assert [item["id"] for item in reloaded.list_items()] == [second["id"]]


def test_export_items_returns_a_snapshot_without_writing_files(tmp_path: Path):
    memory = SemanticMemory(tmp_path)
    item = memory.add("تفضيل واضح", source="user")["item"]
    exported = memory.export_items(limit=20)

    assert exported == [item]
    assert memory.path.exists()
    assert memory.path.parent == tmp_path / "lok_data"
