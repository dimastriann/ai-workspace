# Runtime security

Deep dive for the optional IDE/terminal profile. For usage see
[Runtime IDE and terminal](../guide/runtime.md).

## Containers

| Service | Image | User | Filesystem | Exposure |
|---|---|---|---|---|
| `runtime-init` | alpine | root, one-shot | chowns `api_uploads` to 1000:1000 | none |
| `runtime-ide` | code-server | `coder` (1000) | `api_uploads` read-write | only through Caddy |
| `runtime-terminal` | ttyd | `coder` (1000) | `api_uploads` read-only | only through Caddy |
| `caddy` | caddy | root (edge) | none | localhost ports / TLS in production |

Hardening on both runtime containers:

- `no-new-privileges`, `cap_drop: ALL`, tmpfs `/tmp`
- CPU and memory limits
- no Docker socket, no host mounts beyond the uploads volume
- code-server runs with `--auth none` because Caddy authenticates every request first

## Proxy and auth flow

Caddy exposes three sites; the app and runtime routes are split by port locally and by
hostname in production:

```caddyfile
:8091 {
    forward_auth api:8000 {
        uri /api/auth/verify?role=admin&service=ide
        header_up Connection ""
        header_up Upgrade ""
    }
    reverse_proxy runtime-ide:8080 {
        header_up Host {host}:8091
        header_up X-Forwarded-Host {host}:8091
    }
}
```

Two non-obvious details make websockets work:

1. **Strip `Connection`/`Upgrade` on the auth subrequest.** `forward_auth` clones request
   headers; without this, uvicorn sees a WebSocket-scoped request for the HTTP verify
   route and rejects it with `403 connection rejected` before the IDE loads.
2. **Pin `Host` and `X-Forwarded-Host` including the port.** Caddy drops the port from
   the forwarded host, and code-server compares the browser `Origin`
   (`http://localhost:8091`) against the forwarded host. A missing port fails the origin
   check and every management socket closes with `1006`.

`forward_auth` treats any 2xx as success; FastAPI's `GET /api/auth/verify` enforces the
role (`admin` for the IDE, `member` for the terminal) and returns `204` or an error the
browser receives instead of the proxied content.

## Session auditing

The verify endpoint takes `service=ide|terminal`. Successful checks record
`runtime.<service>.access` audit entries with the actor and IP, throttled to one entry per
user, service, and five-minute window so static assets do not flood the audit log.

## Workspace binding

- The uploads volume contains one directory per workspace (`<workspace_id>`).
- The IDE page opens code-server with `?folder=/home/coder/workspace/<active_workspace>`;
  without a workspace it opens the shared root.
- New workspaces get a `README.md` with the workspace name/description so folders are
  identifiable inside the IDE.
- The terminal starts at the volume root and the mount is read-only.

## Threat model and limits

- **Shared runtime, not multi-tenant.** All admins share one IDE filesystem view; all
  members share one terminal. There is no per-user container isolation yet. Do not expose
  the runtime profile publicly without accepting this and enabling auditing.
- The IDE is admin-only by design; the terminal cannot write files.
- Local URLs: in production use TLS and a shared cookie domain
  (`SESSION_COOKIE_DOMAIN`), keeping runtime hosts behind Caddy.
- Forward auth forwards the session cookie; the runtime services never receive the API
  port or database.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| IDE "failed to connect" / websocket 1006 | Origin check: verify `header_up Host {host}:<port>` and `X-Forwarded-Host` include the port; rebuild Caddy after config changes |
| 403 with empty body before the IDE loads | Auth subrequest rejected as websocket — add `header_up Connection ""` and `header_up Upgrade ""` under `forward_auth` |
| 401/403 from Caddy | Session cookie missing for the runtime host; sign in again, check `SESSION_COOKIE_DOMAIN` in production |
| IDE cannot write files | Re-run `runtime-init` to fix volume ownership |
| Blank iframe | Feature flags off or the `runtime` profile is not running |
| Terminal exits immediately | Inspect `docker compose logs runtime-terminal` |
