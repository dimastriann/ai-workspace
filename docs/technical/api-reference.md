# API and BFF

The browser never calls FastAPI directly. Every request goes to the same-origin Next.js
**BFF** under `/api/*`, which forwards cookies and streams responses.

## Why a BFF

- The API can stay on a private network: only the Next server needs to reach it.
- Session cookies are `httpOnly` and same-origin; the browser never sees API URLs.
- SSE streams are proxied without buffering.
- State-changing requests are additionally protected by a same-origin check.

The BFF is an edge, **not** the authorization boundary: FastAPI enforces roles and
workspace membership on every route.

## Live API reference

FastAPI serves interactive docs and the OpenAPI schema:

- Swagger UI: <http://localhost:8000/docs>
- OpenAPI JSON: <http://localhost:8000/openapi.json>

Port `8000` is published for local development only; keep it internal in production and
use the BFF at <http://localhost:3000>.

## Route map

| Prefix | Purpose |
|---|---|
| `/api/auth` | Login, logout, current user, Caddy forward-auth verify |
| `/api/workspaces` | Workspace CRUD, member list/add/remove |
| `/api/documents` | Upload, list, move, delete, conversions and downloads |
| `/api/folders` | Folder tree CRUD |
| `/api/chat` | Sessions, messages, streaming, regenerate/edit, branches, feedback, export, attachments, projects usage |
| `/api/projects` | Chat project CRUD |
| `/api/agents` | Agent runs (streaming) and run history |
| `/api/workflows` | Workflow CRUD and streaming runs |
| `/api/mcp` | Server CRUD, test/reconnect, status, OAuth start/callback/disconnect |
| `/api/rag` | Semantic reindex jobs (admin) |
| `/api/users` | User management (admin), self password change |
| `/api/settings` | Settings read/update (admin), public flags |
| `/api/skills` | Skill registry |

## Conventions

- JSON in, JSON out; streaming endpoints use `text/event-stream` with `data:` frames.
- Non-members receive `404` for workspace-scoped resources (no existence leak).
- Admin-only and same-origin checks are enforced server-side.
- Secrets are masked in responses; only secret names are listed.
- Rate limits: API, auth, and upload buckets are configurable via `RATE_LIMIT_*`.

## Example: streaming chat through the BFF

```bash
# login (stores the session cookie)
curl -c jar.txt -X POST http://localhost:3000/api/auth/login \
  -H 'content-type: application/json' \
  -d '{"email":"admin@example.com","password":"ChangeMe123!"}'

# stream an answer
curl -N -b jar.txt -X POST http://localhost:3000/api/chat \
  -H 'content-type: application/json' \
  -d '{"message":"Summarize the Q3 roadmap","workspace_id":"<workspace-uuid>"}'
```

The stream emits `start`, `sources`, `token`, and `done` events (or `error`), exactly as
the chat UI consumes them.
