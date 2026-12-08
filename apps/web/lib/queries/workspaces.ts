"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import type { Workspace, WorkspaceMember } from "@/lib/types";

export const workspaceKeys = {
  all: ["workspaces"] as const,
};

async function fetchWorkspaces(): Promise<Workspace[]> {
  const response = await fetch("/api/workspaces");
  if (!response.ok) {
    throw new Error("Failed to load workspaces");
  }
  return (await response.json()) as Workspace[];
}

export function useWorkspaces() {
  return useQuery({ queryKey: workspaceKeys.all, queryFn: fetchWorkspaces });
}

export function useCreateWorkspace() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (input: { name: string; description?: string }): Promise<Workspace> => {
      const response = await fetch("/api/workspaces", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ description: "", ...input }),
      });
      if (!response.ok) {
        throw new Error("Failed to create workspace");
      }
      return (await response.json()) as Workspace;
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: workspaceKeys.all });
    },
  });
}

export const workspaceMemberKeys = {
  byWorkspace: (workspaceId: string) => ["workspace-members", workspaceId] as const,
};

async function fetchWorkspaceMembers(workspaceId: string): Promise<WorkspaceMember[]> {
  const response = await fetch(`/api/workspaces/${encodeURIComponent(workspaceId)}/members`);
  if (!response.ok) {
    throw new Error("Failed to load workspace members");
  }
  return (await response.json()) as WorkspaceMember[];
}

export function useWorkspaceMembers(workspaceId: string | null) {
  return useQuery({
    queryKey: workspaceMemberKeys.byWorkspace(workspaceId ?? ""),
    queryFn: () => fetchWorkspaceMembers(workspaceId ?? ""),
    enabled: Boolean(workspaceId),
  });
}

export function useAddWorkspaceMember(workspaceId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (email: string) => {
      const response = await fetch(`/api/workspaces/${encodeURIComponent(workspaceId)}/members`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ email }),
      });
      if (!response.ok) {
        const detail = (await response.json().catch(() => null)) as {
          detail?: string;
        } | null;
        throw new Error(detail?.detail ?? "Failed to add member");
      }
      return (await response.json()) as WorkspaceMember;
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({
        queryKey: workspaceMemberKeys.byWorkspace(workspaceId),
      });
    },
  });
}

export function useRemoveWorkspaceMember(workspaceId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (userId: string) => {
      const response = await fetch(
        `/api/workspaces/${encodeURIComponent(workspaceId)}/members/${encodeURIComponent(userId)}`,
        { method: "DELETE" },
      );
      if (!response.ok) {
        throw new Error("Failed to remove member");
      }
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({
        queryKey: workspaceMemberKeys.byWorkspace(workspaceId),
      });
    },
  });
}
