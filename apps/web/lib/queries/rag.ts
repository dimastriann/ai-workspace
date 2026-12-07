"use client";

import { useMutation, useQuery } from "@tanstack/react-query";

export interface ReindexStatus {
  job_id: string;
  status: string;
  error: string | null;
}

export function useStartReindex() {
  return useMutation({
    mutationFn: async (workspaceId: string | null) => {
      const query = workspaceId ? `?workspace_id=${encodeURIComponent(workspaceId)}` : "";
      const response = await fetch(`/api/rag/reindex${query}`, { method: "POST" });
      if (!response.ok) {
        throw new Error("Failed to start reindex");
      }
      return (await response.json()) as { job_id: string; status: string };
    },
  });
}

export function useReindexStatus(jobId: string | null) {
  return useQuery({
    queryKey: ["rag-reindex", jobId],
    queryFn: async () => {
      const response = await fetch(`/api/rag/reindex/${encodeURIComponent(jobId ?? "")}`);
      if (!response.ok) {
        throw new Error("Failed to load reindex status");
      }
      return (await response.json()) as ReindexStatus;
    },
    enabled: Boolean(jobId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status === "pending" || status === "running" ? 2000 : false;
    },
  });
}
