# Database and jobs

PostgreSQL is the only mandatory service. It stores metadata, the job queue, settings,
and the audit trail. Files live on the `api_uploads` volume.

## Tables

| Group | Tables | Notes |
|---|---|---|
| Identity | `users`, `sessions` | Argon2 password hashes; sessions are opaque tokens stored hashed with expiry |
| Workspaces | `workspaces`, `workspace_members` | Unique membership per workspace+user; cascades on delete |
| Documents | `documents`, `document_folders`, `document_chunks`, `document_conversions` | Chunks are the retrieval index; documents and folders are workspace-scoped, documents may also be folder- and project-linked |
| Chat | `chat_sessions`, `chat_messages`, `chat_attachments` | Messages form a tree per session (`parent_id`, `active_leaf_id`); attachments are owner-scoped and may be images |
| Chat projects | `chat_projects` | Workspace-scoped; name unique per workspace; `memory_mode` is `workspace` or `project`; sessions and documents reference it with `ON DELETE SET NULL` |
| Agents | `agent_runs`, `agent_steps` | Run status and tool-call history; runs are user-owned |
| Workflows | `workflows`, `workflow_steps` | Ordered steps, user-owned, workspace-scoped |
| MCP | `mcp_servers` | Encrypted headers/env/OAuth bundles, discovery cache metadata, per-tool disables |
| Platform | `app_settings`, `jobs`, `audit_log` | Typed settings (secrets encrypted), durable queue, append-only audit |

## Storage layout

```text
uploads/                                  # api_uploads volume
  <workspace_id>/
    <document_id>_<filename>              # original upload
    converted/<document_id>/              # Markdown/JSON/assets artifacts
  chat/<user_id>/<attachment_id>_<file>   # chat attachments (images)
```

`uploads/` is mounted into the API at `/app/uploads` and into the optional runtime
containers at `/home/coder/workspace` (read-write for the IDE, read-only for the
terminal).

## Job queue

Jobs are rows in `jobs` claimed with:

```sql
SELECT ... FROM jobs
WHERE status = 'pending' AND run_at <= now()
ORDER BY run_at
LIMIT 1
FOR UPDATE SKIP LOCKED;
```

Handlers run in the worker container:

| Kind | Work |
|---|---|
| `document.ingest` | Parse the original, chunk it, replace chunks, mark the document completed/error, then embed into Qdrant when semantic retrieval is enabled |
| `document.convert` | Produce Markdown/JSON (and extracted images) for downloads |
| `rag.reindex` | Backfill embeddings for all completed documents (optionally one workspace) |

Failed jobs retry up to `max_attempts` (default 3; reindex uses 1); the last error is kept
on the row. Ingestion never fails because of embeddings: indexing errors are swallowed
and retrieval falls back to full-text search.

## Migrations

Alembic migrations live in `apps/api/alembic/versions` and must be reversible.

```bash
# apply
docker compose run --rm api alembic upgrade head

# new revision (from apps/api)
uv run alembic revision -m "describe change"

# roll back one
docker compose run --rm api alembic downgrade -1
```

The test suite builds the schema from the SQLAlchemy models with SQLite and foreign keys
enforced, so `ON DELETE` behavior is exercised.

## Backups

- `pg_dump` the database.
- Archive the `api_uploads` volume (original documents, artifacts, attachments).
- Back up `.env` secrets separately.

Restore in reverse order, then run migrations before starting the API.
