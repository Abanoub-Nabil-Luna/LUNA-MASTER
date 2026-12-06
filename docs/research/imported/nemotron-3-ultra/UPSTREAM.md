# Upstream provenance

- Repository: https://github.com/NVIDIA-NeMo/Nemotron
- Pinned commit: bd3d02a948eb41970330c32539dc5d95f50ea642
- Branch at review: main
- Selected paths:
  - `LICENSE` → `docs/research/imported/nemotron-3-ultra/THIRD_PARTY_LICENSE.txt`
  - `usage-cookbook/Nemotron-3-Ultra/README.md` → `docs/research/imported/nemotron-3-ultra/upstream/Nemotron-3-Ultra-README.md`
  - `usage-cookbook/Nemotron-3-Ultra/OpenScaffoldingResources/README.md` → `docs/research/imported/nemotron-3-ultra/upstream/OpenScaffoldingResources-README.md`
  - `usage-cookbook/Nemotron-3-Ultra/vllm_cookbook.ipynb` → `docs/research/imported/nemotron-3-ultra/upstream/vllm_cookbook.ipynb`
- Repository source/documentation license: Apache-2.0 (see THIRD_PARTY_LICENSE.txt).
- Separate model-weight license: OpenMDW License Agreement 1.1 per NVIDIA model card; no weights are included.
- Selection rationale: deployment and OpenAI-compatible serving examples useful for integrating Nemotron with the existing VEIO model router and agent harnesses. Training recipes and multi-node data-preparation assets were not copied because they do not belong in the desktop application runtime.
- Integrity: each source file was fetched from the pinned commit; upstream blob SHAs are recorded in the commit metadata in the transfer report.
