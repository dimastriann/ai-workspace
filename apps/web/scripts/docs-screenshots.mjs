// Generates the documentation screenshots from a running local stack.
//
// Prerequisites:
//   docker compose up -d postgres api worker web
//   pnpm --filter web exec playwright install chromium
//
// Run from the repo root:
//   pnpm --filter web exec node scripts/docs-screenshots.mjs
//
// The script seeds a small demo project, chat, and workflow in the first
// workspace (admin account), captures the screens, and leaves the data in
// place for manual inspection. Nothing secret is displayed.

import { execSync } from "node:child_process";
import { mkdirSync, rmSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { chromium } from "@playwright/test";

const BASE = process.env.DOCS_APP_URL ?? "http://localhost:3000";
const ADMIN_EMAIL = process.env.ADMIN_EMAIL ?? "admin@example.com";
const ADMIN_PASSWORD = process.env.ADMIN_PASSWORD ?? "ChangeMe123!";

const OUT = fileURLToPath(new URL("../../../docs/assets/screenshots/", import.meta.url));

const SEED_SQL = String.raw`
DO $do$
DECLARE
  admin_id uuid;
  ws_id uuid;
  proj_id uuid;
  sess_id uuid;
  prev uuid := NULL;
  mid uuid;
BEGIN
  SELECT id INTO admin_id FROM users WHERE email = 'admin@example.com';
  SELECT id INTO ws_id FROM workspaces ORDER BY created_at LIMIT 1;
  IF admin_id IS NULL OR ws_id IS NULL THEN
    RAISE EXCEPTION 'admin user or workspace missing';
  END IF;

  DELETE FROM chat_messages
  WHERE session_id IN (
    SELECT id FROM chat_sessions
    WHERE title IN (
      'Q3 roadmap review', 'hello from smoke', 'test', 'tes upodateed',
      'Branch smoke', 'New Conversation'
    )
    OR project_id IN (
      SELECT id FROM chat_projects
      WHERE name LIKE 'Smoke Project %' OR lower(name) = 'test'
    )
  );
  DELETE FROM chat_sessions
  WHERE title IN (
    'Q3 roadmap review', 'hello from smoke', 'test', 'tes upodateed',
    'Branch smoke', 'New Conversation'
  )
  OR project_id IN (
    SELECT id FROM chat_projects
    WHERE name LIKE 'Smoke Project %' OR lower(name) = 'test'
  );
  DELETE FROM chat_projects
  WHERE name = 'Research' AND workspace_id = ws_id;
  DELETE FROM chat_projects
  WHERE name LIKE 'Smoke Project %' OR lower(name) = 'test';

  INSERT INTO chat_projects
    (id, workspace_id, name, description, instructions, memory_mode,
     created_by, created_at, updated_at)
  VALUES
    (gen_random_uuid(), ws_id, 'Research',
     'Quarterly planning and policy questions.',
     'Cite the source file for every claim and keep answers under 150 words.',
     'workspace', admin_id, now(), now())
  RETURNING id INTO proj_id;

  INSERT INTO chat_sessions
    (id, workspace_id, user_id, project_id, title, model, created_at, updated_at)
  VALUES
    (gen_random_uuid(), ws_id, admin_id, proj_id, 'Q3 roadmap review', NULL,
     now() - interval '2 hours', now() - interval '1 hour')
  RETURNING id INTO sess_id;

  mid := gen_random_uuid();
  INSERT INTO chat_messages
    (id, session_id, role, content, attachment_ids, alternatives,
     active_alternative, parent_id, created_at)
  VALUES
    (mid, sess_id, 'user',
     'Summarize the Q3 roadmap and flag the top three risks.',
     '[]', '[]', 0, prev, now() - interval '2 hours');
  prev := mid;

  mid := gen_random_uuid();
  INSERT INTO chat_messages
    (id, session_id, role, content, attachment_ids, alternatives,
     active_alternative, parent_id, created_at)
  VALUES
    (mid, sess_id, 'assistant',
     $msg$**Q3 roadmap (from 'Q3-roadmap.md')**

- Deliver workspace projects with memory modes
- Ship document folders and conversion downloads
- Add MCP tools and the optional runtime IDE

**Top risks**

1. **Provider availability** - no LLM key means chat and agents fail; keep a fallback model configured.
2. **Retrieval quality** - semantic search needs a reindex after enabling Qdrant.
3. **Access changes** - new workspace members only see the projects they are added to.$msg$,
     '[]', '[]', 0, prev, now() - interval '110 minutes');
  prev := mid;

  mid := gen_random_uuid();
  INSERT INTO chat_messages
    (id, session_id, role, content, attachment_ids, alternatives,
     active_alternative, parent_id, created_at)
  VALUES
    (mid, sess_id, 'user', 'Which risk is most urgent?',
     '[]', '[]', 0, prev, now() - interval '70 minutes');
  prev := mid;

  mid := gen_random_uuid();
  INSERT INTO chat_messages
    (id, session_id, role, content, attachment_ids, alternatives,
     active_alternative, parent_id, created_at)
  VALUES
    (mid, sess_id, 'assistant',
     '**Provider availability.** It blocks every AI surface at once, while the other two degrade gracefully: lexical fallback keeps retrieval working, and non-members simply get 404s.',
     '[]', '[]', 0, prev, now() - interval '60 minutes');
  prev := mid;

  UPDATE chat_sessions SET active_leaf_id = prev WHERE id = sess_id;
END
$do$;
`;

function seedDatabase() {
  execSync("docker compose exec -T postgres psql -U postgres -d ai_workspace -v ON_ERROR_STOP=1", {
    input: SEED_SQL,
    stdio: ["pipe", "inherit", "inherit"],
  });
}

async function ensureDocument(page, workspaceId, name, content) {
  const list = await page.request.get(`/api/documents/workspace/${workspaceId}`);
  if (list.ok()) {
    const documents = await list.json();
    for (const document of documents) {
      if (document.filename === name) {
        await page.request.delete(`/api/documents/${document.id}`);
      }
    }
  }
  await page.request.post(`/api/documents/upload/${workspaceId}`, {
    multipart: {
      file: { name, mimeType: "text/markdown", buffer: Buffer.from(content) },
    },
  });
}

async function curateWorkspace(page, workspaceId) {
  const folderList = async () =>
    await (await page.request.get(`/api/folders/workspace/${workspaceId}`)).json();
  const folders = await folderList();
  for (const junk of ["Test Folder", "Folder v2"]) {
    const found = folders.find((folder) => folder.name === junk);
    if (found) {
      await page.request.delete(`/api/folders/${found.id}?strategy=move_parent`);
    }
  }
  const ensureFolder = async (name) => {
    const current = await folderList();
    const found = current.find((folder) => folder.name === name);
    if (found) {
      return found.id;
    }
    const created = await page.request.post("/api/folders", {
      data: { workspace_id: workspaceId, name },
    });
    return (await created.json()).id;
  };
  const policies = await ensureFolder("Policies");
  const roadmaps = await ensureFolder("Roadmaps");

  const junkDocuments = new Set([
    "smoke.txt",
    "sample.md",
    "launch-checklist.md",
    "degrade.txt",
    "worker-check.txt",
  ]);
  let documents = await (await page.request.get(`/api/documents/workspace/${workspaceId}`)).json();
  for (const document of documents) {
    if (junkDocuments.has(document.filename)) {
      await page.request.delete(`/api/documents/${document.id}`);
    }
  }
  documents = await (await page.request.get(`/api/documents/workspace/${workspaceId}`)).json();
  for (const document of documents) {
    if (document.filename === "Q3-roadmap.md") {
      await page.request.patch(`/api/documents/${document.id}`, {
        data: { folder_id: roadmaps },
      });
    }
    if (document.filename === "retention-policy.md") {
      await page.request.patch(`/api/documents/${document.id}`, {
        data: { folder_id: policies },
      });
    }
  }
}

async function ensureWorkflow(page, workspaceId) {
  const list = await page.request.get(`/api/workflows?workspace_id=${workspaceId}`);
  if (!list.ok()) {
    return;
  }
  const workflows = await list.json();
  for (const workflow of workflows) {
    if (workflow.name !== "Weekly research digest") {
      await page.request.delete(`/api/workflows/${workflow.id}`);
    }
  }
  if (workflows.some((workflow) => workflow.name === "Weekly research digest")) {
    return;
  }
  await page.request.post("/api/workflows", {
    data: {
      workspace_id: workspaceId,
      name: "Weekly research digest",
      description: "Summarize new documents and list follow-ups.",
      steps: [
        {
          instruction: "Summarize the most recently uploaded documents in this workspace.",
        },
        {
          instruction: "List the follow-up questions an analyst should ask next.",
        },
      ],
    },
  });
}

async function main() {
  rmSync(OUT, { recursive: true, force: true });
  mkdirSync(OUT, { recursive: true });
  seedDatabase();

  const browser = await chromium.launch();
  const context = await browser.newContext({
    baseURL: BASE,
    viewport: { width: 1440, height: 900 },
    deviceScaleFactor: 1.5,
    colorScheme: "dark",
  });
  const page = await context.newPage();
  const shot = (name, fullPage = true) => page.screenshot({ path: `${OUT}${name}`, fullPage });

  // Login.
  await page.goto(`${BASE}/login`);
  await page.waitForTimeout(800);
  await shot("login.png", false);

  await page.getByLabel("Email").fill(ADMIN_EMAIL);
  await page.getByLabel("Password").fill(ADMIN_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL(`${BASE}/`);
  await page.waitForTimeout(1500);

  // Resolve the demo workspace and seed documents/workflow.
  const workspaces = await (await page.request.get("/api/workspaces")).json();
  const workspaceId = workspaces[0].id;
  await ensureDocument(
    page,
    workspaceId,
    "Q3-roadmap.md",
    "# Q3 roadmap\n\n- Projects with memory modes\n- Folders and conversions\n- MCP tools\n",
  );
  await ensureDocument(
    page,
    workspaceId,
    "retention-policy.md",
    "# Data retention policy\n\nDocuments stay until an admin deletes them.\n",
  );
  await ensureWorkflow(page, workspaceId);
  await curateWorkspace(page, workspaceId);

  // Chat with the project group and seeded conversation.
  await page.goto(`${BASE}/chat`);
  await page.getByRole("button", { name: /Q3 roadmap review/ }).click();
  await page.waitForTimeout(2000);
  await page.mouse.move(1000, 500);
  await page.mouse.wheel(0, -8000);
  await page.waitForTimeout(600);
  await shot("chat.png");

  // Project creation modal.
  await page.getByRole("button", { name: "New project" }).click();
  await page.getByPlaceholder("e.g. Research").fill("Product launch");
  await page
    .getByPlaceholder("Custom instructions applied to every chat in this project.")
    .fill("Answer as a product manager and keep responses short.");
  await page.waitForTimeout(500);
  await shot("project-modal.png", false);
  await page.keyboard.press("Escape");

  // Documents and the upload dialog.
  await page.goto(`${BASE}/documents`);
  await page.waitForTimeout(1500);
  await shot("documents.png");
  await page.locator('input[type="file"]').setInputFiles({
    name: "launch-checklist.md",
    mimeType: "text/markdown",
    buffer: Buffer.from("# Launch checklist\n\n- Draft announcement\n"),
  });
  await page.waitForTimeout(600);
  await shot("upload-modal.png", false);
  await page.keyboard.press("Escape");

  // Agents and workflows.
  await page.goto(`${BASE}/agents`);
  await page.waitForTimeout(1500);
  await shot("agents.png");
  await page.getByRole("tab", { name: "Workflows" }).click();
  await page.waitForTimeout(1200);
  await shot("workflows.png");

  // Users.
  await page.goto(`${BASE}/users`);
  await page.waitForTimeout(1500);
  await shot("users.png");

  // Settings, with MCP and semantic index enabled for the cards.
  await page.request.put("/api/settings/features.mcp", { data: { value: true } });
  await page.request.put("/api/settings/features.vector_rag", {
    data: { value: true },
  });
  await page.goto(`${BASE}/settings`);
  await page.waitForTimeout(1800);
  await shot("settings.png");

  await page.getByText("MCP servers").scrollIntoViewIfNeeded();
  await page.waitForTimeout(600);
  await shot("mcp-servers.png", false);

  await page.getByText("Semantic index").scrollIntoViewIfNeeded();
  await page.waitForTimeout(600);
  await shot("semantic-index.png", false);

  await page.getByText("Workspace access").scrollIntoViewIfNeeded();
  await page.waitForTimeout(400);
  await page.getByText("Select a workspace").click();
  await page.getByRole("option", { name: "Demo Workspace" }).click();
  await page.waitForTimeout(900);
  await page.mouse.wheel(0, 220);
  await page.waitForTimeout(400);
  await shot("members.png", false);

  await page.request.put("/api/settings/features.mcp", { data: { value: false } });
  await page.request.put("/api/settings/features.vector_rag", {
    data: { value: false },
  });

  await browser.close();
  console.log(`Screenshots written to ${OUT}`);
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
