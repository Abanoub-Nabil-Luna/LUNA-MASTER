# Upstream provenance

- Repository: https://github.com/a2aproject/a2a-python
- Branch: `main`
- Pinned commit: `3cf42e41727d944c91c636a1139ee696f2b3172b`
- Reviewed: 6 December 2026
- License: Apache-2.0 (upstream LICENSE retained under `upstream/LICENSE`).
- Copied upstream text files are stored under `upstream/` with their original relative paths.
- The selected source/test set is not self-contained and is not imported at runtime.
A file-level `UPSTREAM_BLOB_MANIFEST.tsv` records the original upstream path, Git blob SHA, and local path for all 25 copied upstream files.
The exact manifest additionally includes the Agent Card helper, protocol constants/errors, extension and push-URL validators, and card/JSON-RPC/version end-to-end tests.


Additional exact upstream files copied in this continuation:
- `samples/agent_card_signing.py`
- `tests/utils/jcs_vectors.json` and `tests/utils/jcs_depth_vectors.json`
- `tests/utils/test_jcs.py`
- `tests/utils/test_extension_validator.py`

The manifest now records 30 upstream blobs; all five additional files were verified against the pinned upstream tree. These remain reference-only and do not alter VEIO's fail-closed signed-card policy.
