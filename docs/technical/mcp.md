# MCP internals

How MCP support is implemented. For setup and usage see [MCP servers](../guide/mcp.md).

## Components

| Piece | Location | Responsibility |
|---|---|---|
| `mcp_service` | `apps/api/app/services/mcp_service.py` | Config validation, discovery cache, tool calls, tool specs for agents |
| `mcp_oauth_service` | `apps/api/app/services/mcp_oauth_service.py` | Discovery, dynamic client registration, PKCE flow, token storage/refresh |
| Router | `apps/api/app/routers/mcp.py` | Admin CRUD, test/reconnect, status, OAuth endpoints |
| DB | `mcp_servers` | Transport, target, encrypted secrets, discovery status, per-tool disables |

## Transports

| Transport | SDK path | Notes |
|---|---|---|
| Streamable HTTP | `create_mcp_http_client` + `streamable_http_client` | Default for hosted servers |
| HTTP + SSE | `sse_client` | Legacy endpoints |
| stdio | `stdio_client` + `StdioServerParameters` | Spawns argv inside the API container; env = default environment merged with the encrypted config |

Every operation is wrapped in `asyncio.timeout(config.timeout_seconds)` and opens a fresh
`ClientSession` with `initialize()` before listing or calling tools.

## Discovery and caching

- `discover()` connects, calls `list_tools()`, and returns tool name/description/schema.
- Results are cached in-process per server for **60 seconds**
  (`CACHE_TTL_SECONDS`). Cache is cleared on update/delete.
- Failing servers are skipped: a broken MCP endpoint never blocks chat or agents.
- `test`/`reconnect` persist `last_status`, `last_error`, and `last_checked_at` and
  refresh the cache.

## Tools in chat, agents, and workflows

- Tools are namespaced `mcp__<server_slug>__<tool_slug>` to avoid collisions.
- `list_tool_specs()` returns enabled tools when `features.mcp` is on; entries are merged
  with built-in tools for chat, agent runs, and workflow runs.
- Disabled tools are filtered per server; stdio servers are hidden entirely while
  `features.mcp_stdio` is off.
- Tool output is flattened to text and truncated to 8000 characters; errors are prefixed
  with `MCP tool error:`.
- The model receives each enabled tool's JSON schema; large tool sets increase prompt
  size — disable tools you do not need.

## OAuth implementation

The flow follows the MCP authorization spec:

1. **Discovery** — `GET {origin}/.well-known/oauth-protected-resource` for the resource
   metadata, then `/.well-known/oauth-authorization-server` on the issuer for endpoints.
2. **Dynamic client registration** — `client_name: "AI Workspace"`, the BFF callback URL
   as `redirect_uri`, `grant_types: [authorization_code, refresh_token]`,
   `token_endpoint_auth_method: none` (PKCE public client).
3. **Authorization** — `response_type=code`, `state`, and an S256 PKCE challenge. State
   is random, expires after ten minutes, and is single-use.
4. **Token exchange** — the callback endpoint (`/api/mcp/oauth/callback`) looks up the
   pending state, exchanges the code at the issuer's token endpoint, and stores an
   encrypted bundle on the server row:

   ```json
   {
     "client_id": "...",
     "client_secret": null,
     "token_endpoint": "https://issuer/token",
     "access_token": "...",
     "refresh_token": "...",
     "expires_at": 1793456789.0
   }
   ```

5. **Use** — `_config()` merges `Authorization: Bearer <access_token>` into headers unless
   the admin set an `Authorization` header explicitly (static headers win).
6. **Refresh** — before discovery/tool listing, expired bundles (60-second margin) are
   refreshed with the refresh-token grant; failures leave the server callable with the
   stale token, which then surfaces a normal error.

Callback behavior: the endpoint returns a small HTML page that closes the popup on
success or failure. Audit events: `mcp.oauth_start`, `mcp.oauth_connect`,
`mcp.oauth_disconnect`.

## Validation and security

- URLs must be absolute HTTP(S); credentials in the URL are rejected.
- Hostnames are resolved; loopback is allowed only in development, and
  private/link-local/reserved/multicast addresses are rejected (SSRF guard).
- stdio requires `features.mcp_stdio`; argv is validated (no null bytes, bounded count
  and length) and executed without a shell.
- Headers, environment, and OAuth bundles are Fernet-encrypted with the app secret and
  masked in responses.
- All configuration endpoints are admin-only and same-origin protected.

## Failure modes

| Symptom | Cause |
|---|---|
| Tools missing | Feature flag off, server disabled, all tools disabled, discovery error, or stdio flag off |
| `last_error` after test | Unreachable URL, TLS/auth failure, invalid MCP handshake |
| OAuth start fails | Issuer lacks dynamic registration or metadata |
| Token refresh stops working | Refresh token revoked/expired; reconnect OAuth |
