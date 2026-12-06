# Upstream provenance

- Repository: https://github.com/UKGovernmentBEIS/inspect_ai
- Branch: `main`
- Pinned commit: `f43761f5f239acf4585df32d8e22d42fc881d5a3`
- Reviewed: 6 December 2026
- License: MIT (upstream LICENSE is preserved at `upstream/LICENSE`).
- All copied source, docs and tests are byte-preserving UTF-8 text fetched from the pinned commit.
- Selected paths are listed by their original layout under `upstream/`.
- This is a selected reference snapshot, not a complete distribution and not a runtime dependency.
A file-level `UPSTREAM_BLOB_MANIFEST.tsv` records the original upstream path, Git blob SHA, and local path for all 55 copied upstream files.
The exact manifest includes additional task/dataset, answer/match/classification/math/multi scorers, approval helpers, solver/tool-use, scoring/limits docs, and dataset/scorer tests.

Additional exact-copy batch: `docs/metrics.qmd`, `docs/custom-scorers.qmd`, `docs/multiple-scorers.qmd`, `docs/solvers.qmd`; scorer implementations for cascade/choice/pattern and categorical/aggregate metrics; approval apply/registry/human approver/manager modules; and their focused scorer and human-approval tests. Every added entry is pinned to the original Git blob SHA in `UPSTREAM_BLOB_MANIFEST.tsv`.
