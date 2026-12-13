# VEIO Replay Safety Hardening — 13 December 2026

## Upstream pattern reviewed

OpenAdapt's MIT-licensed Flow API and compile-agent source are preserved under `third_party/openadapt-reference`. The useful design lesson is to separate a replay/rehearsal result from independently verified task completion.

VEIO does not import or execute OpenAdapt's compiled Flow runtime. The current `SessionReplayer` remains the only replay engine.

## Changes

- `modules/core/agents/loky_control_sessions.py`
  - Replayed `open_url` actions now pass through VEIO's existing `validate_public_http_url` guard before the central permission gate and before opening the system browser. Local/private IPs, non-public targets, credentials in URLs, and disallowed ports are refused.
  - Preview text, approval descriptions, and replay JSONL action records omit URL query values and fragments to avoid persisting tokens, session identifiers, or other private parameters.
  - Replay logs now end with an explicit `COMPLETED_UNVERIFIED` state and `verification=unverified`. User stop is recorded as `STOPPED_BY_USER`. The UI response no longer implies that the final user goal was independently verified.
  - Existing safe-action allowlist, app launcher allowlist, and central `luna_gate` authorization remain in place.
- `tests/test_loky_control_sessions_replay_safety.py`
  - Covers unverified outcomes, redaction of URL query/fragment data, refusal of loopback/private URLs before approval/open, and stop-state recording.

## Verification status

The tests were added but **not executed** during the GitHub-only edit. Run:

```powershell
python -m pytest -q tests/test_loky_control_sessions_replay_safety.py tests/test_loky_browser_extraction.py
python -m ruff check modules/core/agents/loky_control_sessions.py tests/test_loky_control_sessions_replay_safety.py
```

The current GitHub Actions environment has returned failures before useful workflow steps/logs on recent commits; no green CI result is claimed for this change. After local tests, validate that a normal public URL can be replayed only after approval and that private/loopback targets are rejected.
