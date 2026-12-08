"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import type { ChatAttachment, ChatModels, ChatSessionSummary } from "@/lib/types";

export const chatModelKeys = { all: ["chat-models"] as const };

export const chatSessionKeys = {
  byWorkspace: (workspaceId: string | null, query = "") =>
    ["chat-sessions", workspaceId ?? "", query] as const,
};

async function fetchModels(): Promise<ChatModels> {
  const response = await fetch("/api/chat/models");
  if (!response.ok) {
    throw new Error("Failed to load chat models");
  }
  return (await response.json()) as ChatModels;
}

export function useChatModels() {
  return useQuery({ queryKey: chatModelKeys.all, queryFn: fetchModels });
}

async function fetchSessions(
  workspaceId: string | null,
  query: string,
): Promise<ChatSessionSummary[]> {
  const params = new URLSearchParams();
  if (workspaceId) {
    params.set("workspace_id", workspaceId);
  }
  if (query.trim()) {
    params.set("q", query.trim());
  }
  const suffix = params.toString() ? `?${params.toString()}` : "";
  const response = await fetch(`/api/chat/sessions${suffix}`);
  if (!response.ok) {
    throw new Error("Failed to load chat sessions");
  }
  return (await response.json()) as ChatSessionSummary[];
}

export function useChatSessions(workspaceId: string | null, query = "") {
  return useQuery({
    queryKey: chatSessionKeys.byWorkspace(workspaceId, query),
    queryFn: () => fetchSessions(workspaceId, query),
  });
}

export function useRenameChatSession(workspaceId: string | null) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (input: { sessionId: string; title?: string; model?: string }) => {
      const response = await fetch(`/api/chat/sessions/${encodeURIComponent(input.sessionId)}`, {
        method: "PATCH",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          ...(input.title !== undefined ? { title: input.title } : {}),
          ...(input.model !== undefined ? { model: input.model } : {}),
        }),
      });
      if (!response.ok) {
        throw new Error("Failed to rename chat session");
      }
      return (await response.json()) as ChatSessionSummary;
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({
        queryKey: ["chat-sessions", workspaceId ?? ""],
      });
    },
  });
}

export function useDeleteChatSession(workspaceId: string | null) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (sessionId: string) => {
      const response = await fetch(`/api/chat/sessions/${encodeURIComponent(sessionId)}`, {
        method: "DELETE",
      });
      if (!response.ok) {
        throw new Error("Failed to delete chat session");
      }
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({
        queryKey: ["chat-sessions", workspaceId ?? ""],
      });
    },
  });
}

export function useUploadChatAttachment() {
  return useMutation({
    mutationFn: async (file: File) => {
      const formData = new FormData();
      formData.append("file", file);
      const response = await fetch("/api/chat/attachments", {
        method: "POST",
        body: formData,
      });
      if (!response.ok) {
        throw new Error(
          response.status === 413
            ? "That file is too large."
            : response.status === 415
              ? "That file type is not supported."
              : "Could not upload the attachment.",
        );
      }
      return (await response.json()) as ChatAttachment;
    },
  });
}

export function useMessageFeedback() {
  return useMutation({
    mutationFn: async (input: { messageId: string; rating: "up" | "down" | null }) => {
      const response = await fetch(
        `/api/chat/messages/${encodeURIComponent(input.messageId)}/feedback`,
        {
          method: "PATCH",
          headers: { "content-type": "application/json" },
          body: JSON.stringify({ rating: input.rating }),
        },
      );
      if (!response.ok) {
        throw new Error("Failed to save feedback");
      }
    },
  });
}
