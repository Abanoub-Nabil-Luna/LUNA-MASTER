"""loky_embeddings.py — طبقة استرجاع هجينة (معجمي + متجهات) لذاكرة LUNA.

المبدأ الصارم: لا متجهات وهمية. لو مفيش مزود embeddings متاح (مفتاح Gemini
أو OpenAI)، الاسترجاع يفضل معجميًا بحتًا والنتيجة تُعلَّم بـ method='lexical'.
المتجهات تُستخدم فقط لإعادة ترتيب نتائج البحث المعجمي عبر RRF، ولا تُخزَّن
نصوص إضافية خارج ذاكرة المستخدم نفسها. كل النداءات تُسجَّل بعددها لاختبار
الكلفة، والفشل يرجع بلا نتائج dense بدل كسر البحث.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import threading
import urllib.request
from typing import Any, Callable, Iterable

RRF_K = 60
MAX_EMBED_ITEMS = 200
CACHE_MAX = 4000


def cosine(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if not na or not nb:
        return 0.0
    return dot / (na * nb)


def rrf_fuse(rankings: list[list[str]], *, k: int = RRF_K, limit: int = 10) -> list[tuple[str, float]]:
    """دمج عدة قوائم ترتيب (معرفات) عبر Reciprocal Rank Fusion."""
    scores: dict[str, float] = {}
    for ranking in rankings:
        for position, item_id in enumerate(ranking):
            scores[item_id] = scores.get(item_id, 0.0) + 1.0 / (k + position + 1)
    fused = sorted(scores.items(), key=lambda pair: pair[1], reverse=True)
    return fused[:max(1, min(int(limit), 100))]


class GeminiEmbedder:
    """embeddings عبر Gemini (text-embedding-004). يعيد None عند أي فشل."""

    MODEL = "text-embedding-004"

    def __init__(self, api_key: str | None = None, timeout: float = 10.0):
        self.api_key = str(api_key or os.getenv("GEMINI_API_KEY", "")).strip()
        self.timeout = max(2.0, min(float(timeout), 30.0))
        self.calls = 0

    @property
    def available(self) -> bool:
        return bool(self.api_key)

    def embed(self, texts: list[str]) -> list[list[float]] | None:
        if not self.api_key or not texts:
            return None
        url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
               f"{self.MODEL}:batchEmbedContents?key={self.api_key}")
        payload = {"requests": [
            {"model": f"models/{self.MODEL}", "content": {"parts": [{"text": str(t)[:8000]}]}}
            for t in texts[:MAX_EMBED_ITEMS]
        ]}
        try:
            request = urllib.request.Request(
                url, data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json", "User-Agent": "LUNA/1.0"})
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                data = json.loads(response.read(8 * 1024 * 1024).decode("utf-8"))
            self.calls += 1
            vectors = [entry.get("values") for entry in data.get("embeddings", [])]
            if len(vectors) != len(payload["requests"]) or any(not v for v in vectors):
                return None
            return vectors
        except Exception:
            return None


class OpenAIEmbedder:
    """embeddings عبر OpenAI (text-embedding-3-small). يعيد None عند أي فشل."""

    MODEL = "text-embedding-3-small"
    ENDPOINT = "https://api.openai.com/v1/embeddings"

    def __init__(self, api_key: str | None = None, timeout: float = 10.0):
        self.api_key = str(api_key or os.getenv("OPENAI_API_KEY", "")).strip()
        self.timeout = max(2.0, min(float(timeout), 30.0))
        self.calls = 0

    @property
    def available(self) -> bool:
        return bool(self.api_key)

    def embed(self, texts: list[str]) -> list[list[float]] | None:
        if not self.api_key or not texts:
            return None
        payload = {"model": self.MODEL, "input": [str(t)[:8000] for t in texts[:MAX_EMBED_ITEMS]]}
        try:
            request = urllib.request.Request(
                self.ENDPOINT, data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json",
                         "Authorization": f"Bearer {self.api_key}",
                         "User-Agent": "LUNA/1.0"})
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                data = json.loads(response.read(16 * 1024 * 1024).decode("utf-8"))
            self.calls += 1
            rows = sorted(data.get("data", []), key=lambda x: x.get("index", 0))
            vectors = [row.get("embedding") for row in rows]
            if len(vectors) != len(payload["input"]) or any(not v for v in vectors):
                return None
            return vectors
        except Exception:
            return None


def embedder_from_env() -> Any | None:
    """أول مزود متاح من البيئة، أو None (يبقى البحث معجميًا فقط)."""
    for candidate in (GeminiEmbedder, OpenAIEmbedder):
        embedder = candidate()
        if embedder.available:
            return embedder
    return None


class HybridRetriever:
    """إعادة ترتيب نتائج البحث المعجمي بمتجهات + RRF، مع كاش محدود."""

    def __init__(self, embedder: Any, *, cache: dict[str, list[float]] | None = None):
        self.embedder = embedder
        self.cache = cache if cache is not None else {}
        self._lock = threading.Lock()

    def _cache_key(self, text: str) -> str:
        return hashlib.sha256(str(text).encode("utf-8", "ignore")).hexdigest()[:32]

    def _vector_for(self, item_id: str, text: str) -> list[float] | None:
        key = self._cache_key(text)
        with self._lock:
            if key in self.cache:
                return self.cache[key]
        vector = None
        if self.embedder is not None:
            vectors = self.embedder.embed([text])
            if vectors and vectors[0]:
                vector = vectors[0]
        if vector is not None:
            with self._lock:
                if len(self.cache) >= CACHE_MAX:
                    self.cache.clear()
                self.cache[key] = vector
        return vector

    def rerank(self, query: str, items: list[dict[str, Any]], *, limit: int = 5) -> tuple[list[dict[str, Any]], str]:
        """items: نتائج معجمية مرتبة تحتوي id/text. يعيد (نتائج, method)."""
        lexical_ids = [str(item.get("id")) for item in items if item.get("id") is not None]
        if self.embedder is None or not items:
            return items[:limit], "lexical"
        query_vectors = self.embedder.embed([query])
        if not query_vectors or not query_vectors[0]:
            return items[:limit], "lexical"
        qvec = query_vectors[0]
        dense: list[tuple[str, float]] = []
        for item in items[:MAX_EMBED_ITEMS]:
            text = str(item.get("text", "")) or str(item.get("title", ""))
            vec = self._vector_for(str(item.get("id")), text)
            if vec is not None:
                dense.append((str(item.get("id")), cosine(qvec, vec)))
        if not dense:
            return items[:limit], "lexical"
        dense.sort(key=lambda pair: pair[1], reverse=True)
        dense_ids = [item_id for item_id, score in dense if score > 0.0]
        fused = rrf_fuse([lexical_ids, dense_ids], limit=limit)
        by_id = {str(item.get("id")): item for item in items}
        results = []
        for item_id, score in fused:
            item = dict(by_id.get(item_id, {}))
            item["rrf_score"] = round(score, 6)
            item["dense_rank"] = dense_ids.index(item_id) + 1 if item_id in dense_ids else None
            results.append(item)
        return results, "lexical+dense+rrf"


def attach_embedder(store: Any, embedder: Any) -> HybridRetriever:
    """يربط مسترجعًا هجينًا بمخزن ذاكرة (UnifiedMemoryStore) إذا لم يكن مرتبطًا."""
    retriever = HybridRetriever(embedder)
    store.hybrid = retriever
    return retriever
