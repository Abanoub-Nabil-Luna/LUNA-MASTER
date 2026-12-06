from __future__ import annotations

from pathlib import Path

from hypothesis import given, settings, strategies as st

from lok_capabilities import LocalKnowledgeBase


def test_sqlite_knowledge_index_persists_search_results(tmp_path):
    source = tmp_path / "sources"
    source.mkdir()
    (source / "notes.md").write_text(
        "# Project Notes\nSQLite FTS5 makes local evidence retrieval faster.",
        encoding="utf-8",
    )

    first = LocalKnowledgeBase(tmp_path / "state")
    assert first.index_folder(source) == {
        "files": 1,
        "characters": len(
            "# Project Notes\nSQLite FTS5 makes local evidence retrieval faster."
        ),
    }
    second = LocalKnowledgeBase(tmp_path / "state")
    results = second.search("SQLite evidence retrieval")

    assert results
    assert Path(results[0]["path"]).name == "notes.md"
    assert "SQLite" in results[0]["excerpt"]


def test_legacy_json_index_is_migrated_without_deleting_original(tmp_path):
    state = tmp_path / "state"
    state.mkdir()
    legacy = state / "knowledge_index.json"
    legacy.write_text(
        '[{"path":"legacy.md","name":"legacy.md","text":"prior migration context"}]',
        encoding="utf-8",
    )

    index = LocalKnowledgeBase(state)
    assert index.search("migration context")
    assert legacy.is_file()
    assert (state / "knowledge_index.sqlite3").is_file()


def test_sensitive_runtime_files_are_not_indexed(tmp_path):
    source = tmp_path / "sources"
    source.mkdir()
    (source / "ordinary.md").write_text("public project notes", encoding="utf-8")
    (source / ".env").write_text("API_KEY=not-for-index", encoding="utf-8")
    (source / "credentials.json").write_text('{"token":"not-for-index"}', encoding="utf-8")
    (source / "chat_history.json").write_text('{"message":"private"}', encoding="utf-8")
    (source / "my_secret_notes.txt").write_text("secret-value", encoding="utf-8")

    index = LocalKnowledgeBase(tmp_path / "state")
    result = index.index_folder(source)
    assert result["files"] == 1
    assert index.search("public project notes")
    assert not index.search("not-for-index")
    assert not index.search("secret-value")


def test_legacy_keyword_fallback_is_bounded_and_uses_same_result_contract(tmp_path):
    source = tmp_path / "sources"
    source.mkdir()
    for number in range(15):
        (source / f"note-{number}.txt").write_text(
            f"project alpha beta evidence {number}", encoding="utf-8"
        )

    index = LocalKnowledgeBase(tmp_path / "state")
    index._fts_available = False
    index.index_folder(source)
    hits = index.search('alpha OR "beta"', limit=1000)

    assert 1 <= len(hits) <= 50
    assert {"path", "name", "excerpt"} <= set(hits[0])


@given(st.text(max_size=500))
@settings(max_examples=75, deadline=None)
def test_arbitrary_unicode_queries_never_break_the_knowledge_search(tmp_path_factory, query):
    state = tmp_path_factory.mktemp("kb")
    source = state / "source"
    source.mkdir()
    (source / "note.md").write_text(
        "Arabic نص عربي English SQLite FTS5 evidence",
        encoding="utf-8",
    )
    index = LocalKnowledgeBase(state / "index")
    index.index_folder(source)

    results = index.search(query, limit=500)
    assert len(results) <= 50
    assert all({"path", "name", "excerpt"} <= set(row) for row in results)
