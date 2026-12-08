# Workspaces and projects

## Workspaces

A **workspace** is a knowledge base: it owns documents, folders, chat sessions, projects,
agent runs, and workflows. Members only see workspaces they are members of; admins see
everything.

- Switch workspaces with the selector at the bottom of the sidebar.
- Creating a workspace makes you its first member.
- Admins manage access in **Settings → Workspace access** (see
  [Administration](administration.md#workspace-access)).

![Workspace switcher at the bottom of the sidebar](../assets/screenshots/documents.png)

## Projects

A **project** groups related conversations inside a workspace, with its own instructions
and a memory scope. Think "ChatGPT projects", but bound to your workspace documents.

![Creating a project with instructions and a memory mode](../assets/screenshots/project-modal.png)

Create one from the chat sidebar with **New project**:

| Field | Purpose |
|---|---|
| **Name** | Group label in the history sidebar |
| **Memory** | `Workspace memory (global)` or `Project memory only` |
| **Instructions** | Appended to the system prompt for every chat in the project |

### Memory modes

| Mode | Retrieval scope |
|---|---|
| **Workspace memory (global)** | The whole workspace: every document, including documents attached to other projects |
| **Project memory only** | Only documents linked to this project |

Documents join a project when they are uploaded with the project selected (see
[Documents → Upload](documents.md#upload)). With project-only memory and no project
documents yet, answers rely on the conversation and instructions alone.

### Using projects

- Click a project header in the sidebar to target it: new chats are created inside it.
- Click **Workspace chats** to go back to plain, workspace-level conversations.
- Sessions created inside a project keep its instructions and memory scope for send,
  regenerate, and edit.
- Use the pencil and trash icons on the project header to edit or delete it. Deleting a
  project **keeps its chats and documents**; they are simply ungrouped (chats appear
  under Workspace chats).

### Where instructions show up

Project instructions are appended to the system prompt after the retrieved context:

```text
You are AI Workspace ... <workspace context>

Project instructions:
Cite the source file for every claim and keep answers under 150 words.
```

## Membership model

- **Admin** — full access to every workspace; manages membership.
- **Member / viewer** — only workspaces they were added to. Non-members get `404` for
  anything inside a workspace they cannot see, so workspace IDs cannot be probed.
- Workspace creators are added automatically; admins add further members by email in
  **Settings → Workspace access**.

The sidebar only ever lists workspaces you can access. If a member says a workspace is
"missing", check the membership list before anything else.
