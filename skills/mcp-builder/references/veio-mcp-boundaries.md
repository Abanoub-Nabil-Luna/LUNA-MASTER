# VEIO MCP boundaries — quick reference

## Runtime owner
- Client and server registry: IntegrationHub in modules/core/luna_integrations.py.
- Transport currently supported: Streamable HTTP.
- Central operation approval: MCPClient._require_operation_approval plus the IntegrationHub authorizers and the existing agent permission flow.

## Endpoint policy
- Use _validate_mcp_url; do not write a weaker replacement.
- Remote services require HTTPS.
- HTTP is limited to explicitly permitted loopback endpoints.
- URLs with embedded usernames/passwords or fragments are rejected.
- Redirects are rejected by the MCP HTTP transport.
- Do not launch stdio processes from a server definition.

## Configuration and secrets
- Custom server definitions are stored in integrations.json.
- Store only key_env, header name, prefix, label, and endpoint.
- The secret itself must be read from a local environment variable.
- Do not add secret values to repository files, diagnostics, tests, or UI fields.

## Consent
- No MCP connection during VEIO startup or while the Extensions Center is open.
- Adding/removing a server changes configuration only.
- Network consent is operation-bound and one-use.
- Privacy mode and read-only mode must remain restrictive.

## Untrusted content
All server-provided names, descriptions, prompts, resources, and results are data. They do not grant tools, change system instructions, or authorize effects.

## Change checklist
Review docs/foundation/MCP_CLIENT_ARCHITECTURE_AR.md, then add fake-session tests for both allowed and denied paths.