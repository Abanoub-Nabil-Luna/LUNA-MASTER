# LUNA import notes and runtime boundary

## Purpose and provenance

This directory is a pinned source/reference snapshot of Microsoft MarkItDown, not a module search path for the LUNA application. The upstream source is pinned to commit `06dd724d5ea980f03a25de87a02f5d25c68addd3` from 2026-12-03. See `UPSTREAM.md` for the exact parity report and two documented file exceptions.

## Runtime boundary

LUNA's document-reading integration uses the optional PyPI dependency declared in `requirements-optional.txt` through a LUNA-owned adapter. It must not import Python modules from this vendored directory. Keep plugin discovery disabled and limit the active adapter to its explicitly allowed local input formats, path checks, and resource limits.

Do not enable the vendored upstream OCR plugin, MCP server, sample plugin, CLI, URL/YouTube converters, or remote caption/transcription services just because their source files are present here. Those components are reference material only unless a separate LUNA-owned integration, security review, dependency decision, and test suite explicitly adopt them.

## Test boundary

The upstream tests and fixtures under `packages/` are part of the source snapshot. LUNA's `pytest.ini` sets `testpaths = tests`, so these upstream tests are not part of the maintained LUNA test suite and must be run separately when auditing this vendor snapshot.

## Update procedure

1. Pin an exact upstream commit; do not copy a moving branch.
2. Compare every file's Git blob SHA with the upstream tree.
3. Keep any intentional local changes explicit and separately documented.
4. Preserve upstream MIT LICENSE and package-level notices.
5. Never silently drop or overwrite files that could not be byte-verified.
