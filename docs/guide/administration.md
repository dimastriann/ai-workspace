# Administration

Admins configure the platform in **Settings** and manage accounts in **Users**. This page
covers the day-to-day administration tasks.

![Settings page](../assets/screenshots/settings.png)

## Platform settings

Settings are typed rows: booleans render as switches, strings as inputs, and secrets as
masked fields. Every change is audited.

### Feature flags

| Setting | Default | Enables |
|---|---|---|
| `features.mcp` | off | MCP tools in chat, agents, and workflows |
| `features.mcp_stdio` | off | Local stdio MCP servers |
| `features.vector_rag` | off | Semantic retrieval via Qdrant + embeddings |
| `features.docling` | off | High-fidelity PDF/DOCX conversion through an optional docling-serve instance (`DOCLING_URL`) |
| `features.terminal` | off | Browser terminal (member and above) |
| `features.code_server` | off | Browser IDE (admin only) |
| `features.qdrant` / `features.redis` | off | Service-availability markers for optional infrastructure |
| `features.agent_shell` | off | Reserved for agent shell access experiments |

### Model configuration

Provider key and base URL come from environment variables (see
[Getting started](getting-started.md#model-provider)). In Settings:

| Setting | Purpose |
|---|---|
| `llm.openai_model` | Default model for new chats and agents |
| `llm.available_models` | Comma-separated list shown in the chat model picker |
| `llm.provider` | Recorded provider name (`openai`, `gemini`, `ollama`) |
| `rag.retriever` | Retrieval backend label (`postgres` by default) |

Model names must match what your provider exposes. With Gemini or OpenRouter, use ids
such as `gemini-2.5-flash` or `anthropic/claude-sonnet-4.5`.

## Users

Open **Users** (admin only):

- **Create** an account with an email, password, and role (`viewer`, `member`, `admin`).
- **Change roles** and **deactivate** accounts.
- Users can change their own password through `POST /api/users/me/password`.

![Users page](../assets/screenshots/users.png)

Role capabilities:

| Role | Can do |
|---|---|
| `viewer` | Read workspaces they belong to, documents, and chat history |
| `member` | Upload, chat, run agents/workflows, create projects |
| `admin` | Everything, plus settings, users, and workspace membership |

## Workspace access

Non-admin users only see workspaces they are members of. Manage membership in
**Settings → Workspace access**:

1. Select a workspace.
2. Add a member by email (**Add member**), or remove one with **Remove**.
3. Members see the workspace in their switcher immediately.

![Workspace access card with the member list](../assets/screenshots/members.png)

Rules:

- Creating a workspace makes the creator a member.
- Admins always see every workspace and do not need a membership row.
- Removing the last member of a workspace leaves it admin-only.

## Semantic index

Semantic retrieval is optional:

1. Start Qdrant (`docker compose --profile optional up -d qdrant`).
2. Enable `features.vector_rag`.
3. Make sure your model provider supports embeddings (the configured gateway is used).
4. In **Settings → Semantic index**, choose a scope (all workspaces or one) and click
   **Reindex**.

New uploads are embedded automatically while the flag is on. The reindex job backfills
documents that were uploaded before, and it runs in the worker; the card shows the job
status. Embedding dimensions are tracked: if the model changes, the collection is
recreated during the next reindex.

![Semantic index card](../assets/screenshots/semantic-index.png)

## Docling conversion

Optional high-fidelity conversion for PDFs and DOCX files:

1. Start the service: `docker compose --profile docling up -d`.
2. Set `DOCLING_URL=http://docling:5001` in `.env` (add `DOCLING_API_KEY` if the
   service requires one) and restart `api` and `worker`.
3. Enable `features.docling` above.

Conversions that request **image extraction** continue to use the local converter; text
conversions go through Docling with automatic fallback on any error.

## MCP servers

Configure remote or local tools under **Settings → MCP servers**. See
[MCP servers](mcp.md) for transports, OAuth, and tool toggles.

## Runtime services

Enable the IDE/terminal flags after starting the `runtime` profile. See
[Runtime IDE and terminal](runtime.md).

## Audit trail

Security-relevant actions are appended to `audit_log` with actor, action, target,
details, IP, and timestamp. This includes:

- logins (`auth.login`) and runtime access (`runtime.ide.access`,
  `runtime.terminal.access`),
- settings changes and user management,
- document upload/delete/convert/move, folder changes,
- project create/update/delete and workspace membership changes,
- MCP server changes, OAuth connect/disconnect, tool tests,
- workflow changes and semantic reindex requests.

The table is append-only from the application's perspective; read it directly from
Postgres when you need a report.
