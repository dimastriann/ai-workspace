# RBAC Matrix

## Roles

| Role | Intent |
|---|---|
| `viewer` | Read-only access to workspaces, documents, and chat history |
| `member` | Upload documents, chat, and run agents |
| `admin` | Manage users, settings, skills, and future runtime features |

## Endpoint permissions

| Endpoint | viewer | member | admin |
|---|---|---|---|
| `GET /auth/me` | ✅ | ✅ | ✅ |
| `POST /auth/logout` | ✅ | ✅ | ✅ |
| `GET /workspaces` | ✅ | ✅ | ✅ |
| `GET /workspaces/{id}` | ✅ | ✅ | ✅ |
| `POST /workspaces` | — | ✅ | ✅ |
| `GET /documents/{workspace_id}` | ✅ | ✅ | ✅ |
| `POST /documents/upload/{workspace_id}` | — | ✅ | ✅ |
| `POST /chat/stream` | — | ✅ | ✅ |
| `POST /agents/runs` | — | ✅ | ✅ |
| `GET /agents/runs` | — | ✅ | ✅ |
| `GET /agents/runs/{id}` | — | ✅ | ✅ (or owner) |
| `GET /skills` | ✅ | ✅ | ✅ |
| `GET /skills/{name}` | — | ✅ | ✅ |
| `GET /settings` | — | — | ✅ |
| `PUT /settings/{key}` | — | — | ✅ |
| `GET /users` | — | — | ✅ |
| `POST /users` | — | — | ✅ |
| `PATCH /users/{id}` | — | — | ✅ |

`POST /users/me/password` is available to every authenticated user.

## Workspace membership

Non-admin users only see and use workspaces they are members of. Admins see every
workspace and manage membership via `GET/POST /workspaces/{id}/members` and
`DELETE /workspaces/{id}/members/{user_id}` (admin-only, audited). Creating a workspace
grants the creator access. Unauthorized workspace access returns `404` so workspaces
cannot be enumerated.

| Endpoint | viewer | member | admin |
|---|---|---|---|
| `GET /workspaces/{id}/members` | member | member | any workspace |
| `POST /workspaces/{id}/members` | - | - | yes |
| `DELETE /workspaces/{id}/members/{user_id}` | - | - | yes |

## Enforcement rules

- Authorization is enforced in FastAPI dependencies (`require_viewer`,
  `require_member`, `require_admin`, `require_workspace_access`), never only in the UI.
- The Next BFF forwards the session cookie; it does not make authorization decisions.
- Admin actions and logins are written to `audit_log`.
- Future terminal/IDE features are admin-only, disabled by default, and must not mount
  the Docker socket.
