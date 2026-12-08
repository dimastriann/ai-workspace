# Agents

Agents run bounded, tool-calling tasks against a workspace and stream their progress.

![Agents page with the single-task form](../assets/screenshots/agents.png)

## Running a task

1. Select a workspace (the run is scoped to it).
2. Optionally pick a **skill**; a skill narrows the tools the agent may use.
3. Enter the instruction and start the run.

While running, the page streams:

- the agent's visible reasoning/output,
- tool calls with their names, statuses, and outputs,
- a final status (`completed` or `error`).

Runs are history entries: the agent page lists your recent runs per workspace. Runs are
private to their owner.

## Skills

Skills are server-side definitions that pair instructions with a tool allowlist (for
example "documents only" or "search + calculator"). They are loaded from the repository's
skills directory by the API; ask an admin which skills are deployed.

## Limitations

- Agents need an LLM key.
- Tool rounds are bounded (a hard stop after a few rounds) to keep runs predictable.
- Agents see the workspace through retrieval and the tools you allow — they do not have
  shell access; the optional runtime terminal is a separate, explicit feature.
