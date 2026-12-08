# AI Workspace

AI Workspace is a self-hosted AI platform that combines **chat**, **retrieval over your
own documents**, **agents**, **linear workflows**, **MCP tools**, and an optional
**browser IDE/terminal** in one stack.

![AI chat with a project and a grounded conversation](assets/screenshots/chat.png)

## What it does

- **Chat with your documents** — workspace-scoped retrieval (Postgres full-text by
  default; Qdrant semantic search optional) with streamed answers and source chunks.
- **Projects inside workspaces** — group chats, give them custom instructions, and pick
  a memory scope: the whole workspace or only the project's documents.
- **Documents that keep their history** — folders, type/size validation, Markdown/JSON
  conversion with extracted images, and downloadable artifacts.
- **Agents and workflows** — bounded tool-calling runs and ordered multi-step
  workflows, streamed step by step.
- **MCP servers** — remote HTTP/SSE servers and local stdio processes, with OAuth
  support, per-tool switches, and namespaced tools.
- **Optional runtime** — code-server and a terminal behind Caddy forward auth, opened at
  the active workspace directory.
- **Admin controls** — feature flags, model configuration, workspace members, semantic
  reindexing, and an audit trail.

## Why it is built this way

- **PostgreSQL is the only mandatory service.** Redis, Qdrant, the Rust parser, and the
  IDE/terminal are optional profiles. The core app degrades gracefully without them.
- **The browser only talks to the Next.js BFF.** The FastAPI API stays internal; every
  `/api/*` call is same-origin, and authorization is enforced server-side.
- **Secrets stay encrypted.** Provider keys, MCP headers and OAuth tokens are encrypted
  with the app secret and masked in the UI.

## Start here

<div class="grid cards" markdown>

- [**Getting started**](guide/getting-started.md) — run the stack, configure a model,
  sign in.
- [**AI chat**](guide/chat.md) — sessions, projects, attachments, branches, export.
- [**Documents**](guide/documents.md) — upload, folders, conversion, retrieval.
- [**Architecture**](technical/architecture.md) — components, data flows, trust
  boundaries.

</div>

## Stack

| Layer | Technology |
|---|---|
| Web | Next.js 16, React 19, TypeScript, Tailwind 4, TanStack Query, Zustand |
| API | FastAPI, SQLAlchemy 2, Alembic, Pydantic |
| Jobs | Postgres queue with `FOR UPDATE SKIP LOCKED` |
| Retrieval | Postgres FTS (default), Qdrant (optional) |
| LLM | Any OpenAI-compatible gateway: OpenAI, Gemini, OpenRouter, Ollama, vLLM |
| Runtime (optional) | code-server, ttyd, Caddy (forward auth) |
| Tooling | pnpm, uv, Biome, ruff, mypy, pytest, Playwright, MkDocs Material |

The source lives at
[github.com/dimastriann/ai-workspace](https://github.com/dimastriann/ai-workspace) under
the MIT license.
