# AI chat

Chat is the primary surface: streamed answers grounded in the active workspace, grouped
into sessions and projects, with branches, attachments, and export.

![AI chat with a project and a grounded conversation](../assets/screenshots/chat.png)

## Sessions

- **New chat** starts a session; the first message names it.
- Sessions are grouped in the sidebar by project, then by **Workspace chats** for plain
  sessions.
- Use the search box to filter sessions of the current workspace.
- Rename and delete sessions from the row menu (deleting removes its messages).

## Sending a message

- Type in the composer and press <kbd>Enter</kbd>; <kbd>Shift</kbd>+<kbd>Enter</kbd> adds
  a newline.
- Answers stream token by token; **Stop** cancels the stream and keeps what arrived.
- When retrieval finds workspace chunks, source chips appear above the answer with the
  file name and chunk number.
- Pick a model per session from the header picker; the choice is stored on the session.

### Slash commands

| Command | Action |
|---|---|
| `/mcp` | Open the MCP panel for this session |
| `/info` | Show chat, workspace, and MCP context |
| `/help` | List available commands |
| `/clear` | Clear the current conversation view |
| `/new` | Start a new conversation |

## Projects and memory

New chats are created inside the selected project (click a project header to select it).
Project instructions and the memory scope apply automatically, including on regenerate
and edit. See [Workspaces and projects](workspaces-projects.md#projects).

## Branches: regenerate and edit

Conversations form a tree per session:

- **Regenerate** replaces the last answer with a new branch; switch between answers with
  the `<` / `>` controls on the message.
- **Edit** a user message to create a sibling branch. The original message stays intact —
  switch back from the same controls.
- Editing preserves the message's attachments; the composer lets you remove inherited
  images or attach new ones before saving.
- Only the active branch is sent to the model, and only the active branch is exported.

## Attachments

Attach up to five files per message:

- **Text-like files** (PDF, Markdown, CSV, text, code) are extracted and injected as
  labelled context.
- **Images** (PNG, JPEG, WebP, GIF) are stored and sent to the model as image content for
  the current message. The model must support vision; answers are only as good as the
  model's image handling.
- Images render as thumbnails in the composer and in the conversation; the file route is
  owner-only.
- History is text-only for older messages: an image is sent with the message it belongs
  to, not re-sent on every later turn.

## Reading tools

- **Feedback** — thumbs up/down on assistant answers, stored per message for later
  evaluation. Clicking the active rating clears it.
- **Export** — the header link downloads the active conversation as Markdown.
- **Load earlier messages** — long sessions load the newest 100 messages; the button
  pages in older ones until the start.

## MCP tools in chat

When MCP servers are configured and enabled, their tools are available to the model.
Type `/mcp` to inspect servers and toggle individual tools for the current session only.
See [MCP servers](mcp.md).

## Requirements

Chat needs an LLM key. Without one, the stream ends with a provider error that is shown
above the composer; sessions, projects, and attachments still work.
