# Inspect AI — selected evaluation and approval references

- Upstream: https://github.com/UKGovernmentBEIS/inspect_ai
- Pinned commit: `f43761f5f239acf4585df32d8e22d42fc881d5a3` (6 December 2026)
- License: MIT; the upstream LICENSE and project pyproject are retained.
- Import scope: 55 exact upstream files covering scorer/metric contracts, exact-match/math/classification/model-graded scoring, solver chains/tool use, datasets/tasks, approval policies, categorical/aggregate metrics, multiple-scorer guides, focused scorer/solver/approval documentation and regression tests.

## Why this project was selected

VEIO already has a small native `loky_eval.py` suite, but the research audit identified systematic evaluations as a major quality gap. Inspect AI has mature patterns for:
- separating test samples, task execution, solvers, scorers and aggregate metrics;
- exact-match and model-graded scoring, grader model selection, and score aggregation;
- tool-call approval decisions and policy matching;
- dataset/sample metadata, resource limits and sandbox boundaries;
- testing graders and approval policies with focused unit tests.

These are useful references for expanding VEIO's own eval suite without replacing its agent loop, permission gate, task orchestration or runtime.

## Imported source layout

The upstream subtree is preserved beneath `upstream/`, including the original license, pyproject dependency manifest, selected source files, docs and tests. This is a curated set, not a full copy of the 2,500+ file upstream repository.

## Compatibility and activation

Reference-only. No Inspect dependency was added to VEIO requirements, no upstream modules are imported at startup, and no test suite from this snapshot is included in VEIO's active pytest collection. Inspect's implementation is tightly integrated with its own model/task/logging framework and should not be copied into `modules/` as-is.

The most useful next implementation is a VEIO-native evaluation schema and runner that borrows the separation of samples, scorers and metrics while continuing to use the existing VEIO ToolAgent and local permission rules. Model graders must remain optional, clearly identified, and separate from the model being evaluated where possible.


## Additional selected files

The continuation adds official metrics/custom-scorer/multiple-scorer/solver guides; cascade, choice and pattern scorers; categorical and aggregate metrics; approval apply/registry and human approver/manager contracts; and focused scorer and human-approval regression tests. The manifest is the authoritative list of all 55 source files.
