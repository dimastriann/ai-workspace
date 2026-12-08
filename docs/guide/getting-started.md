# Getting started

## Requirements

- Docker Desktop (or Docker Engine + Compose v2)
- `pnpm` (only for local tooling and tests)
- `uv` (optional, for running the API outside Docker)

## 1. Configure the environment

```bash
git clone https://github.com/dimastriann/ai-workspace.git
cd ai-workspace
cp .env.example .env
```

Edit `.env` and set at least:

| Variable | Value |
|---|---|
| `APP_SECRET_KEY` | Random string, e.g. `openssl rand -hex 32` |
| `ADMIN_EMAIL` | Bootstrap admin email |
| `ADMIN_PASSWORD` | Bootstrap admin password |
| `OPENAI_API_KEY` | Your model provider key (see below) |

The admin account is created automatically the first time the API starts.

### Model provider

Chat, agents, workflows, and semantic embeddings need an LLM. AI Workspace talks to any
OpenAI-compatible endpoint:

=== "OpenAI"

    ```env
    LLM_PROVIDER=openai
    OPENAI_API_KEY=sk-...
    ```

=== "Gemini"

    ```env
    LLM_PROVIDER=gemini
    OPENAI_API_KEY=<google-ai-studio-key>
    ```

=== "OpenRouter (Claude, Llama, ...)"

    ```env
    LLM_PROVIDER=openai
    OPENAI_API_KEY=sk-or-...
    OPENAI_BASE_URL=https://openrouter.ai/api/v1
    ```

=== "Ollama (local)"

    ```env
    LLM_PROVIDER=ollama
    OLLAMA_BASE_URL=http://host.docker.internal:11434
    ```

After signing in as an admin, choose the model names under **Settings →
`llm.openai_model` and `llm.available_models`** (for example `gemini-2.5-flash`, or an
OpenRouter id such as `anthropic/claude-sonnet-4.5`).

!!! tip
    Everything except model-backed features works without a key: login, workspaces,
    documents, uploads, ingestion, projects, and settings. Chat and agents return a
    provider error until a key is configured.

## 2. Start the stack

```bash
docker compose build
docker compose up -d postgres
docker compose run --rm api alembic upgrade head
docker compose up -d api worker web
```

Open <http://localhost:3000> and sign in with the bootstrap admin.

![Login page](../assets/screenshots/login.png)

## 3. First steps

1. Create a **workspace** (the knowledge base) from the sidebar switcher.
2. Open **Documents** and upload a PDF, Markdown, or text file. The worker parses and
   chunks it in the background; the status flips to `completed`.
3. Open **AI Chat**, ask a question about the document, and check the source chips under
   the answer.
4. Optional: create a **project** in the chat sidebar to keep related conversations
   together with their own instructions and memory scope.

## Optional services

```bash
# Semantic retrieval (embeddings + Qdrant), Rust parser, Redis accelerator
docker compose --profile optional up -d qdrant parser redis

# High-fidelity PDF/DOCX conversion (set DOCLING_URL=http://docling:5001)
docker compose --profile docling up -d docling

# Browser IDE (admin only) and terminal (member and above)
docker compose --profile runtime up -d
```

Each optional profile is additive: skipping it never blocks the core app. See
[Runtime IDE and terminal](runtime.md) and [Documents](documents.md) for details.

## Where data lives

- Postgres volume `postgres_data` — all metadata and the job queue.
- Uploads volume `api_uploads` — original files, conversion artifacts, chat attachments.
- `.env` — configuration and secrets (never commit it).

Resetting everything (destroys data):

```bash
docker compose down -v
```

## Updating

```bash
git pull
docker compose build
docker compose run --rm api alembic upgrade head
docker compose up -d
```

## Troubleshooting

| Symptom | Fix |
|---|---|
| Signed in but every call returns 401 | Clear cookies for `localhost`; the session cookie is host-scoped |
| Chat answers with a provider error | `OPENAI_API_KEY` missing or the model name is wrong — check Settings |
| Upload stays `processing` | The worker is not running: `docker compose up -d worker` |
| Semantic retrieval never finds anything | Enable `features.vector_rag`, start `qdrant`, and run a reindex in Settings |
| IDE shows "failed to connect" | Rebuild the Caddy container; see [Runtime security](../technical/runtime.md#troubleshooting) |
