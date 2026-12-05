from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

import loky_embeddings as embeddings  # noqa: E402


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, _limit=-1):
        return self.payload


def test_ollama_embeddings_require_explicit_opt_in(monkeypatch):
    monkeypatch.delenv("LOKY_EMBEDDING_PROVIDER", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("LOKY_OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    assert embeddings.OllamaEmbedder().available is False
    assert embeddings.embedder_from_env() is None


def test_ollama_embeddings_send_only_to_loopback_and_do_not_pull_models(monkeypatch):
    monkeypatch.setenv("LOKY_EMBEDDING_PROVIDER", "ollama")
    monkeypatch.setenv("LOKY_OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    monkeypatch.setenv("LOKY_OLLAMA_EMBEDDING_MODEL", "nomic-embed-text")
    calls = []

    def fake_urlopen(request, timeout=None):
        calls.append((request, timeout))
        return FakeResponse({"embeddings": [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]]})

    monkeypatch.setattr(embeddings.urllib.request, "urlopen", fake_urlopen)
    embedder = embeddings.embedder_from_env()
    assert isinstance(embedder, embeddings.OllamaEmbedder)
    vectors = embedder.embed(["ذاكرة محلية", "local memory"])
    assert vectors == [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]]
    request, timeout = calls[0]
    assert request.full_url == "http://127.0.0.1:11434/api/embed"
    assert json.loads(request.data.decode("utf-8")) == {
        "model": "nomic-embed-text",
        "input": ["ذاكرة محلية", "local memory"],
    }
    assert timeout is not None
    assert len(calls) == 1  # no automatic /api/pull or model download


def test_ollama_remote_hosts_are_rejected_even_with_cloud_keys(monkeypatch):
    monkeypatch.setenv("LOKY_EMBEDDING_PROVIDER", "ollama")
    monkeypatch.setenv("LOKY_OLLAMA_BASE_URL", "https://embedding.example.com")
    monkeypatch.setenv("GEMINI_API_KEY", "configured-but-must-not-fallback")
    assert embeddings.embedder_from_env() is None


def test_ollama_invalid_or_mismatched_vectors_fall_back_to_lexical(monkeypatch):
    monkeypatch.setenv("LOKY_EMBEDDING_PROVIDER", "ollama")
    monkeypatch.setenv("LOKY_OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    monkeypatch.setattr(
        embeddings.urllib.request,
        "urlopen",
        lambda *_args, **_kwargs: FakeResponse({"embeddings": [[0.1, 0.2]]}),
    )
    embedder = embeddings.OllamaEmbedder()
    assert embedder.embed(["first", "second"]) is None
    # A one-item query must fail too, otherwise the retriever can still use a
    # partial/mismatched provider response and mask the intended lexical fallback.
    monkeypatch.setattr(
        embeddings.urllib.request,
        "urlopen",
        lambda *_args, **_kwargs: FakeResponse({"embeddings": []}),
    )
    retriever = embeddings.HybridRetriever(embedder)
    results, method = retriever.rerank(
        "memory",
        [{"id": "a", "text": "memory"}, {"id": "b", "text": "other"}],
        limit=2,
    )
    assert method == "lexical"
    assert [item["id"] for item in results] == ["a", "b"]


def test_auto_provider_order_remains_backward_compatible(monkeypatch):
    monkeypatch.setenv("LOKY_EMBEDDING_PROVIDER", "auto")
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-test-key")
    monkeypatch.setenv("OPENAI_API_KEY", "openai-test-key")
    monkeypatch.setenv("LOKY_OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    embedder = embeddings.embedder_from_env()
    assert isinstance(embedder, embeddings.GeminiEmbedder)
