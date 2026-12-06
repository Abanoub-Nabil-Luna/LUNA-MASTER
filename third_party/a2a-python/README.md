# A2A Python SDK — selected protocol, card-security and interoperability references

- Upstream: https://github.com/a2aproject/a2a-python
- Pinned commit: `3cf42e41727d944c91c636a1139ee696f2b3172b` (6 December 2026)
- License: Apache-2.0; original upstream LICENSE retained.
- Imported scope: 30 exact upstream files covering Agent Card resolution/build helpers, JSON-RPC and HTTP helpers, JWS/JCS signing/verification, protocol/version/security validators, error handling, and focused interoperability/security tests, JCS canonicalization vectors and Agent Card signing examples.

## Why these files were selected

VEIO already has a VEIO-owned A2A 1.0 JSON-RPC client in `modules/core/luna_integrations.py`. It validates the Agent Card shape, HTTPS/public targets, same-origin endpoint selection, response bounds, and central one-use network approvals. It intentionally rejects signed Agent Cards today because it has no JWS/JCS verifier.

The upstream SDK supplies strong references for the missing standards work, including card metadata validation, push-notification URL validation, extension checks and protocol errors:
- `card_resolver.py` and its tests: Agent Card retrieval, parsing, compatibility and validation cases;
- `signing.py` + `_jcs.py`: JWS signature construction/verification and canonical JSON;
- signing interoperability vectors/tests: cross-implementation signature behavior;
- JSON-RPC transport tests: request/response, error, streaming and transport edge cases;
- version validator/tests: protocol-version header behavior.

## Additional signing and canonicalization references

The snapshot now also includes `samples/agent_card_signing.py`, the official JCS regular/depth test vectors, `tests/utils/test_jcs.py`, and `tests/utils/test_extension_validator.py`. These files provide extra conformance cases for reviewing the signed-card boundary; they do not make VEIO accept signed cards.

## Compatibility boundary

This is a selected reference snapshot, not a runnable SDK or an enabled dependency. It omits the generated protobuf type tree, server implementation, REST/gRPC transports, persistence, database migrations, plugins and the SDK's transitive dependencies. The copied files must be read together with the exact pinned upstream tree when adapting anything.

No signed Agent Card is accepted by VEIO merely because these files now exist. A future implementation must bind key discovery to a verified, same-origin trust policy; pin allowed signature algorithms; validate canonicalized payloads; prevent JWK URL SSRF; and preserve VEIO's one-use network approval gate for all remote requests. Until these conditions and VEIO-specific tests exist, the current fail-closed behavior remains correct.
