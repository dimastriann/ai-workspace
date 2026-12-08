# Workflows

Workflows are ordered, reusable multi-step tasks. Each step is an instruction (optionally
with a skill) executed in sequence, with the previous outputs available as context.

![Workflow list and runner on the agents page](../assets/screenshots/workflows.png)

## Creating a workflow

1. Open **Agents → Workflows**.
2. Click **New workflow**, give it a name and description.
3. Add ordered steps: one instruction per step, up to ten steps. Each step may pin a
   skill.
4. Save.

Workflows are private to their owner and scoped to the workspace, so they only appear
when that workspace is active.

## Running a workflow

1. Select a workflow in the list.
2. Optionally provide run input (a question or focus for the first step).
3. Click **Run workflow** and watch the steps stream: each step reports its status,
   tokens, and any tool calls.
4. If a step fails, the run stops with an error on that step.

## Notes

- Workflows are **linear** in this version; branching/DAG execution is planned.
- Retrieval comes from the same workspace used for chat.
- An LLM key is required.
- Workflow runs are recorded as agent runs, so they also appear in the runs history.
