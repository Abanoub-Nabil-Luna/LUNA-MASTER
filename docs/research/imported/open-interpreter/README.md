# Open Interpreter — selected source references

- Official current repository: https://github.com/openinterpreter/openinterpreter
- Upstream branch: `main`
- Pinned commit: `c26b3c78ecd1e1180091e74a281c6ddc1d7118a7`
- License: Apache-2.0; exact upstream license in `THIRD_PARTY_LICENSE.txt`.

## Selection

23 upstream files were selected for:
- Windows sandbox selection/setup and configuration;
- filesystem and process sandboxing;
- command execution policy and permission TOML;
- approval request handling and protocol permission schemas;
- sandbox management/policy transformation;
- Windows-specific sandbox and execution-policy tests;
- Cargo metadata needed to understand upstream crate boundaries.

## Compatibility boundary

This is a partial reference snapshot from a large Rust/Codex-derived workspace, not a drop-in library. The selected files import many internal upstream crates. Nothing was compiled or executed, and no Rust dependencies or sandbox runtime were added to VEIO/LUNA. Adaptation requires a separate design, dependency review and Windows security testing.

The community-maintained Python fork `endolith/open-interpreter` and the separate `openinterpreter/01` voice interface use AGPL-3.0 and were not copied.
