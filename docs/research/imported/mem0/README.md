# Mem0 — imported reference

- Upstream: https://github.com/mem0ai/mem0
- Upstream ref: main
- Upstream commit: cae3d8cda89437863e047a311688d7f44cceef60
- License: Apache-2.0 (original LICENSE retained under source/)
- Imported: selected memory orchestration, storage, embedding abstraction, and vector-store abstraction files.

The Mem0 framework is not installed or vendored as a runtime. Its local-embedding pattern is adapted in `modules/core/loky_embeddings.py::OllamaEmbedder` and `HybridRetriever`, and the active app wires the selected embedder into LUNA memory. Enable explicitly with `LOKY_EMBEDDING_PROVIDER=ollama`; only loopback HTTP is accepted, no model is pulled automatically, and failures preserve lexical search. The Mem0 memory framework and vector-store implementations remain reference-only to avoid duplicating LUNA memory and storage.
