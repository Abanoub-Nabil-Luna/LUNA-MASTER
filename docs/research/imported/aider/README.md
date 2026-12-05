# Aider source references

Source: https://github.com/Aider-AI/aider
License: Apache-2.0 (see THIRD_PARTY_LICENSE.txt).

Reference-only source snapshots, not runtime imports:
- `repomap.py`: syntax-aware repository map using tree-sitter tags and token budgeting.
- `linter.py`: language-aware lint execution and diagnostics.
- `architect_coder.py` + `architect_prompts.py`: separate planning/architect pass from editor pass, with user confirmation before edits.

These files depend on Aider-specific classes and packages. Adapt concepts and tests to LUNA's agent/tool contracts; do not import them directly into runtime.
