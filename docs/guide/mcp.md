# MCP servers

AI Workspace can expose tools from **Model Context Protocol** servers to chat, agents,
and workflows. MCP is optional, admin-managed, and disabled by default.

![MCP servers card in Settings](../assets/screenshots/mcp-servers.png)

## Enable MCP

1. Sign in as an admin and open **Settings**.
2. Turn on `features.mcp`.
3. (Only for local stdio servers) also turn on `features.mcp_stdio`.
4. Under **MCP servers**, add a server and click **Test** to discover its tools.

## Supported transports

| Transport | Use |
|---|---|
| **Streamable HTTP** | Hosted MCP endpoints (GitHub, Atlassian, internal services) |
| **HTTP + SSE** | Legacy endpoints that expose an SSE event stream |
| **Local process (stdio)** | Commands spawned inside the API container (behind `features.mcp_stdio`) |

## Configuration

| Field | Notes |
|---|---|
| **Name** | Unique; used to namespace tools as `mcp__<name>__<tool>` |
| **URL** | Absolute HTTP(S) endpoint for remote transports; HTTPS required outside development |
| **Headers** | JSON object, usually an `Authorization` header; encrypted at rest, values never returned |
| **Command** | stdio only: JSON argv array, e.g. `["uvx", "mcp-server-git"]` — no shell involved |
| **Environment** | stdio only: JSON object merged over a minimal default environment; encrypted at rest |
| **Timeout** | Per connect/list/call, 1–60 seconds |
| **Enabled** | Disabled servers contribute no tools |

All discovered tools are enabled by default; use the **Test** dialog to disable
individual tools.

## OAuth for remote servers

Remote servers that require user authorization use the MCP authorization flow:

1. Click **Connect OAuth**. The app discovers the server's authorization server,
   registers itself dynamically, and opens the provider's consent page in a popup.
2. Approve access; the popup redirects back and closes itself.
3. Tokens are stored encrypted on the server row and sent as bearer credentials on tool
   calls. Expired access tokens are refreshed automatically.
4. **Disconnect OAuth** removes the stored tokens.

An explicitly configured `Authorization` header always wins over OAuth tokens.

## Using tools

- Tools are namespaced per server to avoid collisions.
- Chat, agent runs, and workflow runs merge built-in tools with enabled MCP tools.
- In chat, type `/mcp` to inspect status and toggle tools **for the current session
  only**; a new chat resets the toggles.
- Members can view status and reconnect; only admins change configuration.
- Discovery is cached briefly; a failing server is skipped and never blocks chat.

## Security

- Configuration and tests are admin-only and same-origin protected.
- URLs are validated; private, loopback, link-local, and reserved addresses are rejected.
- Secrets (headers, environment, OAuth tokens) are encrypted with the app secret and
  masked in API responses and logs.
- stdio servers execute local processes inside the API container and are gated behind
  `features.mcp_stdio`; commands are validated argv lists.
- Tool calls are truncated, bounded by the timeout, and audited.

For implementation details see [MCP internals](../technical/mcp.md).

## Troubleshooting

| Symptom | Check |
|---|---|
| Test fails | URL reachability, auth header, TLS, timeout |
| No tools in chat | `features.mcp` on, server enabled, tools not disabled, `/mcp` toggles |
| OAuth connect fails | Provider supports dynamic client registration and PKCE |
| stdio server rejected | Enable `features.mcp_stdio` and verify the argv command exists in the API image |
