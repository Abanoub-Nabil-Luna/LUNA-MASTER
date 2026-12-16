# VEIO — Phase 1: Persistent App Connections

**Branch:** \`codex/persistent-app-connections-2026-12-16\`  
**Base:** \`main\` at \`3ee1dde0990f59082237bbed37a981f5ca2c213f\`  
**Scope:** Optional durable metadata storage for the existing universal connector ConnectionManager. No OAuth token values are stored.

## What changed

- ConnectionManager accepts an optional \`store_path\`; the default in-memory mode remains backward compatible.
- Persistent records contain provider/account metadata, granted scopes, connection state, timestamps, revocation reason, and a Vault reference only.
- Writes use a same-directory temporary file, flush + fsync, atomic replace, a restrictive POSIX file mode, and the repository's shared cross-process path lock.
- Reads validate schema version, exact record shape, canonical identities, scope limits, state, timestamps, duplicate accounts, credential-like values, file type, path redirection, and a 512 KiB size ceiling.
- Corrupt or unsupported stores fail closed. The implementation never silently replaces a damaged connection store with an empty one.
- Mutations reload the latest disk state under the path lock, write before publishing the new in-memory state, and refresh reads so another VEIO process's revocation is observed.
- VeioIntegrationHub accepts \`connection_store_path\` and passes it to the existing manager.

## Regression coverage added

- Restart persistence and scope restoration.
- Revocation persistence and removal of the Vault reference.
- Cross-instance visibility of revocation.
- Corrupt and unsupported schema rejection without resetting the file.
- Raw credential rejection in \`token_ref\`.
- Invalid scope collection rejection.
- Atomic write failure does not expose an uncommitted connection.
- Path traversal and duplicate account records are rejected.
- Hub-level persistent-store injection.

## Validation status

The tests were added but were not executed in this GitHub-only editing session. No claim is made that pytest, Ruff, Windows behavior, or OAuth against a real provider passed. Run:

\`\`\`powershell
python -m pytest tests/test_veio_connectors_approval.py -q
ruff check modules/integration/veio_connectors.py tests/test_veio_connectors_approval.py
python -m py_compile modules/integration/veio_connectors.py
\`\`\`

## Explicit limitations

- This change provides durable connection metadata, not OAuth token acquisition or token encryption. Token values must remain in the existing VEIO Vault; only references belong in this file.
- The application must pass a user-data path when constructing VeioIntegrationHub to enable persistence. The default constructor remains in-memory for compatibility.
- Windows ACL verification and real account reconnect/disconnect flows require a Windows acceptance run.


## OAuth lifecycle wiring follow-up

- `main.py` now creates a per-user `ConnectionManager` at the existing VEIO user-data root and injects it into `ExtensionManager`.
- `ExtensionManager` mirrors provider/account/scopes and connection state after the OAuth-protected `tools/list` request succeeds.
- OAuth disconnect and server removal revoke the metadata record after clearing the existing encrypted session.
- `list_mcp_servers()` reconciles the secondary metadata index against the encrypted OAuth session status without issuing network requests.
- If the connection index is corrupt, it is not reset; only the secondary index is disabled and the failure is audited.
- No OAuth access/refresh token, authorization code, or client secret is copied into the metadata index.
- Added focused lifecycle and compatibility regression tests. These tests have not yet been executed in this editing session.


## OAuth policy and connection control-plane follow-up

- Added a reviewed provider registry for the MCP protocol and the official app endpoints already presented by the VEIO Apps Center.
- The desktop composition root creates one ConnectionControlPlane over the existing per-user connection metadata store.
- The Apps Center evaluates any statically declared OAuth scopes before network authorization and browser login.
- Administrative scopes are blocked by default; write and uncatalogued scopes require a separate scope-review prompt. VEIO's central network approval remains a separate gate.
- The control plane coordinates the existing scope guard, connection usage budget, explicit health probe service, OAuth diagnostics and dry-run reconciler. It does not execute provider actions or refresh tokens.
- Unknown dynamic-provider scopes are not fabricated by VEIO; the provider consent screen remains authoritative when no static scope list is declared.
- Added control-plane and provider-catalog regression tests. Runtime tests and Ruff are still required before treating this phase as verified.


## Provider persistence and metadata backup follow-up

- Added a path-safe, atomic provider-registry store under the per-user VEIO configuration directory. Compare-and-swap digests reject stale writes; corrupt or unsupported stores are never silently replaced.
- The curated provider catalog is saved at providers.json. If that file cannot be read safely, VEIO uses the in-memory built-in catalog for this run and records an audit event without overwriting the file.
- Added token-free connection-metadata export and dry-run import. Imports always create revoked records with empty token references, so the user must sign in again.
- The control plane exposes export, import-preview and confirmed-import methods. Backups include account identifiers and scopes; they must be kept in a user-protected location.
- The fast GitHub quality gate now includes the new integration, provider-catalog, backup and control-plane test modules. Actual CI execution remains pending.


## Tamper-evident connection activity history

- The per-user activity ledger now persists a hash-chained sequence for connection and control-plane decisions.
- The control plane exposes verification, filtered query and safe export methods; snapshots report ledger availability, chain validity and event count.
- Activity queries now return the earliest unseen events first; `next_sequence` is a lossless forward cursor, so repeated small pages cannot skip or duplicate history.
- The desktop audit callback writes allow-listed metadata to the local ledger and still forwards events to the existing LOK audit service. A corrupt ledger is never reset and does not block the existing application audit. The adapter explicitly projects each callback to the ledger allow-list before append, dropping personal and free-form fields while preserving the LOK audit payload.
- Activity tests cover concurrency, tampering, sensitive-field rejection, symlink/path safety, file limits and atomic write failure. CI execution remains pending.

## Persistent usage quota store

- Added a SQLite-backed usage ledger with WAL, full synchronous commits, busy-timeout handling and atomic reservation transactions.
- Daily call counters, minute-window events and burst tokens survive restarts. Cross-process transactions prevent multiple VEIO instances from overspending the same quota.
- Account names are converted to one-way fingerprints; the database does not store emails, account IDs, tokens or request payloads.
- Pending leases survive restarts and can be enumerated through the control plane for explicit recovery. A recovered lease must still match the database record before it can be settled or released.
- Main desktop startup now points the control plane at connection_usage.sqlite3. A corrupt or unsupported database causes the control plane to fail closed rather than silently fall back to fresh in-memory quotas.


## OAuth flow and provider lifecycle controls

- Added a separate PKCE S256 OAuth flow guard for custom authorization flows. It binds each callback to one exact redirect URI and one high-entropy state, consumes the callback once, expires old attempts and removes verifier material when an attempt is terminal.
- The guard does not perform network requests or replace the official MCP SDK OAuth implementation. Its ephemeral grant must be handed directly to the existing secure token-exchange code and must never be logged.
- Added a provider lifecycle manager for custom connectors. Install/update/review/enable/disable/remove are previewed as immutable digest-bound plans with expiry and compare-and-swap protection.
- User-installed manifests are forced to user-defined trust and disabled on installation. Built-in identifiers are reserved. Manual trust review and activation are separate steps.
- Provider removal rechecks active connections and requires explicit revocation consent. Registry changes are persisted using the provider store's expected-digest check; on persistence failure the in-memory registry is restored.
- The control plane now exposes the PKCE attempt lifecycle and provider lifecycle plan/apply methods.
- Added OAuth, provider lifecycle and control-plane integration tests to the fast quality gate. Actual execution results are still required before the batch can be considered ready.


## Unified connection diagnostics

- Added a read-only diagnostic collector across connection metadata, provider manifests, OAuth expiry metadata, connection health, durable quota storage, and the tamper-evident activity ledger.
- The report identifies unreviewed enabled providers, curated-catalog drift, memory/disk registry drift, unhealthy circuits, expired OAuth sessions, unsettled quota reservations, malformed stores and invalid activity chains.
- Findings use provider/action metadata and one-way resource fingerprints. Account names, email addresses, raw tokens and request payloads are excluded from diagnostic reports.
- Reports are digest-verifiable, retained in a bounded in-memory history, exportable as structured JSON, and comparable between runs to show newly introduced, persisting and resolved findings.
- Diagnostics are read-only and make no provider network calls or automatic repairs.
- Added 24 tests for privacy, tamper detection, store drift, OAuth status, health failures, quota leases and report integrity.


## Named integration policy profiles

- Added four immutable presets: Strict, Balanced, Read Only and Reviewed Developer Tools.
- Each profile defines provider/action risk ceilings, OAuth access ceilings, unknown-scope handling, exact provider/action allowlists, exact/suffix DNS domain rules, central approval requirements and daily/minute/burst/pending usage limits.
- Administrative OAuth scopes remain denied by the built-in presets. Write and destructive actions are independently gated and still require the existing VEIO central permission flow.
- Custom profile create/update/activate/delete operations use short-lived digest-bound plans. Built-in profiles cannot be overwritten or deleted.
- Profile settings can be exported/imported as a digest-verified document with no account or credential data.
- The control plane exposes profile evaluation, usage ceilings and confirmed lifecycle operations; it does not bypass the connection scope guard or execution permission gate.


## Final production additions and validation boundary

- The named policy-profile catalog is available through the control plane, with Strict, Balanced, Read Only and Reviewed Developer presets.
- Profile evaluation is an additional ceiling only; every provider operation must still pass the existing connection scope guard and central VEIO permission gate.
- Custom profiles can be created, updated, activated and deleted only through short-lived digest-confirmed mutation plans. Built-in profiles are immutable on import.
- The repository batch must exceed 10,000 nonblank, non-comment production Python additions before it is presented as ready for a single merge. Tests, docs and workflow lines are counted separately.
- Runtime CI and Windows desktop verification have not yet been confirmed; no test is described as passing until GitHub Actions reports a completed successful job.


## Persistent profile catalog

- The selected connector policy profile and custom profile definitions now persist to a separate per-user JSON catalog.
- Writes are atomic, cross-process locked and protected by a compare-and-swap digest. Corrupt/unsupported files fail closed and are never silently reset.
- Desktop startup requires a durable profile store before policy-profile mutations can be applied. An in-memory-only runtime cannot silently lose a user's selected security policy.
- Policy profile mutation/import restores the previous in-memory catalog if the durable save fails.


## Policy profile diagnostics and drift detection

- The read-only diagnostics report now inspects the active policy profile and its persisted catalog.
- It flags invalid active policy settings, administrative-scope allowances, a privacy profile with unreviewed-provider access, abandoned profile plans, missing persistent stores and memory/disk drift.
- The diagnostic collector does not import, repair or overwrite policy catalogs. It only reads and reports.
- Added tests for profile-store atomicity, stale-write rejection, restart persistence and diagnostics of external disk changes.
