import { expect, test } from "@playwright/test";

const ADMIN_EMAIL = process.env.ADMIN_EMAIL ?? "admin@example.com";
const ADMIN_PASSWORD = process.env.ADMIN_PASSWORD ?? "ChangeMe123!";
const PROJECT_NAME = `Smoke Project ${Date.now()}`;

test("smoke: login, workspace, ingestion, project, chat, members", async ({ page }) => {
  // Login.
  await page.goto("/login");
  await page.getByLabel("Email").fill(ADMIN_EMAIL);
  await page.getByLabel("Password").fill(ADMIN_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL("http://localhost:3000/", { timeout: 20_000 });

  // Create a workspace on a fresh database; otherwise reuse the first one.
  // Decide from the API so the UI query races cannot mislead the branch.
  const initial = await page.request.get("/api/workspaces");
  const initialList = (await initial.json()) as { name: string }[];
  let workspaceName = initialList[0]?.name ?? "";
  await page.goto("/documents");
  if (initialList.length === 0) {
    workspaceName = "Smoke Workspace";
    await page.getByRole("button", { name: "Create workspace" }).click({ timeout: 20_000 });
    await page.getByLabel("Name").fill(workspaceName);
    await page.getByRole("button", { name: "Create", exact: true }).click();
    await expect(page.getByText(workspaceName).first()).toBeVisible({
      timeout: 20_000,
    });
  }

  // Resolve the workspace id through the BFF (same session cookies).
  const workspaces = await page.request.get("/api/workspaces");
  expect(workspaces.ok()).toBeTruthy();
  const workspaceList = (await workspaces.json()) as { id: string; name: string }[];
  const workspace = workspaceList.find((item) => item.name === workspaceName);
  expect(workspace).toBeTruthy();
  const workspaceId = workspace?.id ?? "";

  // Upload through the BFF and wait for the worker to finish ingestion.
  const upload = await page.request.post(`/api/documents/upload/${workspaceId}`, {
    multipart: {
      file: {
        name: "smoke.txt",
        mimeType: "text/plain",
        buffer: Buffer.from("smoke ingestion content"),
      },
    },
  });
  expect(upload.ok()).toBeTruthy();

  await expect
    .poll(
      async () => {
        const response = await page.request.get(`/api/documents/workspace/${workspaceId}`);
        if (!response.ok()) {
          return "failed";
        }
        const documents = (await response.json()) as {
          filename: string;
          status: string;
        }[];
        return documents.find((doc) => doc.filename === "smoke.txt")?.status;
      },
      { timeout: 60_000, intervals: [1000, 2000, 3000] },
    )
    .toBe("completed");

  // Projects: create through the chat sidebar and verify it renders.
  await page.goto("/chat");
  await page.getByRole("button", { name: "New project" }).click();
  await page.getByPlaceholder("e.g. Research").fill(PROJECT_NAME);
  await page.getByRole("button", { name: "Create", exact: true }).click();
  await expect(page.getByRole("button", { name: `Edit ${PROJECT_NAME}` })).toBeVisible({
    timeout: 20_000,
  });

  // Chat: the message is accepted and the stream settles (no LLM key in CI,
  // so the turn ends with an error event; the pipe must still work).
  await page.getByPlaceholder("Message AI Workspace...").fill("hello from smoke");
  await page.getByRole("button", { name: "Send", exact: true }).click();
  await expect(page.getByText("hello from smoke").first()).toBeVisible({ timeout: 20_000 });
  // While streaming the Send button becomes Stop; it returns when the turn ends.
  await expect
    .poll(async () => page.getByRole("button", { name: "Send", exact: true }).isVisible(), {
      timeout: 30_000,
    })
    .toBe(true);

  // Settings renders the workspace access management card.
  await page.goto("/settings");
  await expect(page.getByText("Workspace access")).toBeVisible({ timeout: 20_000 });
});
