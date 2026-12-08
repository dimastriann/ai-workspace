# Runtime IDE and terminal

The optional `runtime` compose profile adds a browser IDE ([code-server](https://github.com/coder/code-server))
and a browser terminal ([ttyd](https://github.com/tsl0922/ttyd)) on top of the same
workspace files. It is disabled by default and never required by the core app.

## Enable

1. Start the profile:

    ```bash
    docker compose --profile runtime up -d
    ```

2. In **Settings**, enable `features.code_server` (IDE) and/or `features.terminal`.
3. The sidebar shows **IDE** (admin only) and **Terminal** (member and above) once the
   flags are on.

Rebuild the runtime images after changing build args:

```bash
docker compose --profile runtime build runtime-ide runtime-terminal
```

## URLs

| Service | Local URL |
|---|---|
| App (through Caddy) | <http://localhost:8090> |
| IDE | <http://localhost:8091> |
| Terminal | <http://localhost:8092> |

Locally, each service uses its own port so the host-scoped session cookie reaches Caddy
forward auth. In production, use hostnames (for example `app.example.com`,
`ide.example.com`, `terminal.example.com`) with TLS and a shared cookie domain.

## Access model

| Role | IDE | Terminal |
|---|---|---|
| Admin | Yes | Yes |
| Member | No | Yes, read-only filesystem |
| Viewer | No | No |

Caddy calls `GET /api/auth/verify?role=...&service=...` on every request before proxying;
FastAPI checks the session and role. Session access is audited (`runtime.ide.access`,
`runtime.terminal.access`), throttled to one entry per user, service, and five-minute
window.

## Workspace binding

Both services mount the same `api_uploads` volume used by documents:

- IDE: `/home/coder/workspace` (read-write)
- Terminal: `/home/coder/workspace` (read-only)

Each app workspace has a subdirectory named by workspace id, holding its uploaded
documents and conversion artifacts.

- The **IDE page follows the active workspace**: it opens code-server at
  `/home/coder/workspace/<workspace_id>` (or the shared root when no workspace is
  selected).
- The **terminal always starts at the shared root** (ttyd has no per-session working
  directory). The terminal page shows the active workspace's directory to `cd` into.
- New workspaces are stamped with a `README.md` containing the workspace name and
  description, so folders are identifiable inside the IDE.

## Optional language runtimes

The runtime image is minimal by default. Add Node and/or Python at build time:

```bash
docker compose --profile runtime build \
  --build-arg INSTALL_NODE=true \
  --build-arg INSTALL_PYTHON=true \
  runtime-ide runtime-terminal
```

Or set `RUNTIME_INSTALL_NODE=true` / `RUNTIME_INSTALL_PYTHON=true` in `.env` before a
profile build.

## Operations

- `runtime-init` runs once and gives the shared volume to the non-root `coder` user
  (uid 1000). If the IDE cannot write, re-run it:
  `docker compose --profile runtime up runtime-init`.
- Both services run as a non-root user with dropped capabilities, no Docker socket,
  `no-new-privileges`, tmpfs `/tmp`, and CPU/memory limits.
- IDE access is admin-only; the terminal filesystem is read-only. This is intentionally
  a shared runtime: it is not yet per-user isolated.

For the threat model and proxy details see
[Runtime security](../technical/runtime.md).
