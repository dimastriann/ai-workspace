# Testing and CI

Every change must leave the repository green. Gates run locally through lefthook
(pre-commit and pre-push) and in GitHub Actions.

## Gates

| Area | Gate | Command |
|---|---|---|
| API lint | ruff | `uv run ruff check .` (from `apps/api`) |
| API format | ruff format | `uv run ruff format --check .` |
| API types | mypy | `uv run mypy .` |
| API tests | pytest | `uv run pytest` |
| Web lint/format | Biome | `pnpm lint` |
| Web types | tsc | `pnpm typecheck` |
| Web unit tests | vitest | `pnpm test` |
| Web build | Next build | `pnpm --filter web build` |
| Docs | MkDocs strict | `mkdocs build --strict` |
| Commits | commitlint | Conventional Commits, enforced by the hook |

`mkdocs build --strict` fails on broken internal links and unknown nav entries, so the
docs are part of the gate set.

## API tests

- Run against in-memory SQLite with the schema created from the models and **foreign keys
  enforced** (so `ON DELETE` behavior matches Postgres).
- External systems are faked: MCP transports, embeddings, Qdrant, and provider streams.
- Deterministic: no network, no LLM calls.
- Bug fixes should include a regression test; behavior and contracts are preferred over
  implementation details.

Useful fixtures live in `apps/api/tests/conftest.py` (`db_session`, `auth_client`,
`member_client`, `viewer_client`, `grant_workspace_access`).

## Web unit tests

Vitest + Testing Library with jsdom. Component behavior is tested directly (theme
toggle, form switches, UI primitives) and hooks are tested with `renderHook` (for example
the workflow event stream).

## Browser tests (E2E)

Playwright lives in `apps/web/e2e`:

- `login.spec.ts` — login page renders.
- `smoke.spec.ts` — full-stack smoke: admin login, workspace bootstrap, upload + worker
  ingestion, project creation, a chat turn, and the settings card.

Run against a local stack:

```bash
docker compose up -d
cd apps/web
E2E_NO_SERVER=1 pnpm exec playwright test
```

Without `E2E_NO_SERVER`, Playwright starts `pnpm dev` itself (used for the UI-only
specs).

## Workflows

| Workflow | Trigger | What runs |
|---|---|---|
| `ci.yml` | push/PR with matching changes | API and web static checks, unit tests, build, Rust parser checks |
| `e2e.yml` | code changes | Builds the Docker images, migrates, starts the stack, runs Playwright (login + smoke), uploads reports on failure |
| `docs.yml` | docs changes | `mkdocs build --strict` and deploy to GitHub Pages |

The E2E job migrates **before** starting the API: startup bootstraps the admin user and
would otherwise hit missing tables.

## Documentation screenshots

The guide screenshots are generated from a running stack (demo data only):

```bash
docker compose up -d
pnpm --filter web exec node scripts/docs-screenshots.mjs
```

The script seeds a demo project, conversation, documents, and workflow, then captures
every image under `docs/assets/screenshots/`. Re-run it whenever the UI changes
meaningfully.

## Pre-commit vs pre-push

- **Pre-commit** — fast checks on staged files (ruff/format, mypy, Biome) plus
  commitlint.
- **Pre-push** — full test suites and builds.

If a hook rejects a commit, fix the issue and commit again; never bypass with
`--no-verify` unless explicitly agreed.
