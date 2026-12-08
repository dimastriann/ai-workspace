"use client";

import { useState } from "react";

import { McpServersPanel } from "@/components/mcp-servers-panel";
import { Button, Card, Select, Switch } from "@/components/ui";
import { useMe } from "@/lib/queries/auth";
import { useReindexStatus, useStartReindex } from "@/lib/queries/rag";
import { useSettings, useUpdateSetting } from "@/lib/queries/settings";
import {
  useAddWorkspaceMember,
  useRemoveWorkspaceMember,
  useWorkspaceMembers,
  useWorkspaces,
} from "@/lib/queries/workspaces";
import type { SettingValue } from "@/lib/types";

import styles from "./page.module.css";

function isSecret(key: string): boolean {
  return key.includes("api_key") || key.includes("secret");
}

function SettingRow({ name, value }: { name: string; value: SettingValue }) {
  const update = useUpdateSetting();
  const secret = isSecret(name);
  const [draft, setDraft] = useState(
    typeof value === "string" && value !== "********" ? value : "",
  );

  if (typeof value === "boolean") {
    return (
      <div className={styles.row}>
        <code className={styles.label}>{name}</code>
        <div className={styles.toggle}>
          <Switch
            checked={value}
            label={name}
            onChange={(checked) => update.mutate({ key: name, value: checked })}
          />
          <span>{value ? "Enabled" : "Disabled"}</span>
        </div>
      </div>
    );
  }

  return (
    <div className={styles.row}>
      <code className={styles.label}>{name}</code>
      <div className={styles.inputGroup}>
        <input
          className={styles.input}
          type={secret ? "password" : "text"}
          value={draft}
          placeholder={secret ? "••••••••" : ""}
          onChange={(event) => setDraft(event.target.value)}
        />
        <Button
          size="sm"
          variant="secondary"
          loading={update.isPending}
          disabled={secret && draft.length === 0}
          onClick={() =>
            update.mutate({ key: name, value: draft }, { onSuccess: () => secret && setDraft("") })
          }
        >
          Save
        </Button>
      </div>
    </div>
  );
}

export default function SettingsPage() {
  const { data: user } = useMe();
  const { data: settings, isLoading, error } = useSettings();

  if (user && user.role !== "admin") {
    return (
      <div className={styles.container}>
        <p className={styles.notice}>Admin access required.</p>
      </div>
    );
  }

  return (
    <div className={styles.container}>
      <header className={styles.header}>
        <h1 className={styles.title}>Settings</h1>
        <p className={styles.secondary}>Global configuration and feature flags.</p>
      </header>

      <Card header="Platform settings">
        {isLoading ? <div className={styles.notice}>Loading…</div> : null}
        {error ? <div className={styles.notice}>Failed to load settings.</div> : null}
        {settings ? (
          <div className={styles.rows}>
            {Object.entries(settings).map(([key, value]) => (
              <SettingRow key={key} name={key} value={value} />
            ))}
          </div>
        ) : null}
      </Card>

      <div className={styles.section}>
        <McpServersPanel enabled={Boolean(settings?.["features.mcp"])} />
      </div>

      <div className={styles.section}>
        <SemanticIndexCard enabled={Boolean(settings?.["features.vector_rag"])} />
      </div>

      <div className={styles.section}>
        <WorkspaceAccessCard />
      </div>
    </div>
  );
}

function WorkspaceAccessCard() {
  const { data: workspaces = [] } = useWorkspaces();
  const [workspaceId, setWorkspaceId] = useState("");
  const [email, setEmail] = useState("");
  const [error, setError] = useState<string | null>(null);
  const { data: members = [], isLoading } = useWorkspaceMembers(workspaceId || null);
  const addMember = useAddWorkspaceMember(workspaceId);
  const removeMember = useRemoveWorkspaceMember(workspaceId);

  async function handleAdd() {
    const value = email.trim();
    if (!value || !workspaceId) {
      return;
    }
    setError(null);
    try {
      await addMember.mutateAsync(value);
      setEmail("");
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not add member.");
    }
  }

  return (
    <Card header={<span>Workspace access</span>}>
      <p className={styles.notice}>
        Admins see every workspace. Members only see workspaces listed here.
      </p>
      <div className={styles.reindexRow}>
        <Select
          label="Workspace"
          value={workspaceId}
          onChange={(next) => {
            setWorkspaceId(next);
            setError(null);
          }}
          options={[
            { value: "", label: "Select a workspace" },
            ...workspaces.map((workspace) => ({
              value: workspace.id,
              label: workspace.name,
            })),
          ]}
        />
      </div>
      {workspaceId ? (
        <>
          {isLoading ? <p className={styles.notice}>Loading members…</p> : null}
          {!isLoading && members.length === 0 ? (
            <p className={styles.notice}>No members yet; only admins can access it.</p>
          ) : null}
          <div className={styles.memberList}>
            {members.map((member) => (
              <div key={member.user_id} className={styles.memberRow}>
                <span>
                  {member.email} <em>({member.role})</em>
                </span>
                <Button
                  size="sm"
                  variant="ghost"
                  loading={removeMember.isPending}
                  onClick={() => void removeMember.mutateAsync(member.user_id)}
                >
                  Remove
                </Button>
              </div>
            ))}
          </div>
          <div className={styles.reindexRow}>
            <input
              className={styles.memberInput}
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="member@example.com"
              type="email"
              aria-label="Member email"
            />
            <Button loading={addMember.isPending} onClick={() => void handleAdd()}>
              Add member
            </Button>
          </div>
          {error ? <p className={styles.notice}>{error}</p> : null}
        </>
      ) : null}
    </Card>
  );
}

function SemanticIndexCard({ enabled }: { enabled: boolean }) {
  const { data: workspaces = [] } = useWorkspaces();
  const startReindex = useStartReindex();
  const [scope, setScope] = useState("");
  const [jobId, setJobId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const { data: status } = useReindexStatus(jobId);

  async function handleReindex() {
    setError(null);
    try {
      const job = await startReindex.mutateAsync(scope || null);
      setJobId(job.job_id);
    } catch {
      setError("Could not start the reindex job.");
    }
  }

  const jobFinished = status?.status === "completed" || status?.status === "failed";

  return (
    <Card
      header={
        <div className={styles.headerRow}>
          <span>Semantic index</span>
        </div>
      }
    >
      {!enabled ? (
        <p className={styles.notice}>
          Semantic retrieval is off. Enable <code>features.vector_rag</code>, the{" "}
          <code>qdrant</code> compose profile, and an embedding-capable LLM key first.
        </p>
      ) : (
        <>
          <p className={styles.notice}>
            Embed all completed documents so semantic search covers uploads made before the feature
            was enabled. Runs in the background.
          </p>
          <div className={styles.reindexRow}>
            <Select
              label="Scope"
              value={scope}
              onChange={setScope}
              options={[
                { value: "", label: "All workspaces" },
                ...workspaces.map((workspace) => ({
                  value: workspace.id,
                  label: workspace.name,
                })),
              ]}
            />
            <Button
              loading={startReindex.isPending}
              disabled={Boolean(jobId && !jobFinished)}
              onClick={() => void handleReindex()}
            >
              Reindex
            </Button>
          </div>
          {status ? (
            <p className={styles.notice}>
              Job {status.job_id.slice(0, 8)}: <strong>{status.status}</strong>
              {status.error ? ` - ${status.error}` : ""}
            </p>
          ) : null}
          {error ? <p className={styles.notice}>{error}</p> : null}
        </>
      )}
    </Card>
  );
}
