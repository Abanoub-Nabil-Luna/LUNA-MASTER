# OpenAdapt reference snapshot

- Upstream: https://github.com/OpenAdaptAI/OpenAdapt
- Pinned commit: `a0c1b2dc6e03a78440938d79d4cf4f6e6ba77123`
- License: MIT; original LICENSE retained.
- Scope: current Python Flow API and compile-agent reference for record → compile → replay workflows.
- Runtime status: reference only. Not imported as a package or executed by VEIO.
- VEIO adaptation target: `modules/core/agents/loky_control_sessions.py`. Useful ideas include draft/admit boundaries, parameterized replay, explicit verification against a system of record, and recording provenance.
- Preserve VEIO's stricter replay allowlist: typing, keypresses, shell, drag, and sensitive targets remain non-replayable. Replayed actions must retain the central permission gate and exact user approval.
- OpenAdapt documents a rehearsal outcome as `COMPLETED_UNVERIFIED`; VEIO must not claim task success without independent verification.
- Source blob hashes are recorded in `UPSTREAM_BLOB_MANIFEST.tsv`.
