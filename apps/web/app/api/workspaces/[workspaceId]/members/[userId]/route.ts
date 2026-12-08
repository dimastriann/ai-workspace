import { proxyWithCookies } from "@/lib/api";

export const dynamic = "force-dynamic";

export async function DELETE(
  request: Request,
  context: { params: Promise<{ workspaceId: string; userId: string }> },
) {
  const { workspaceId, userId } = await context.params;
  return proxyWithCookies(
    `/api/workspaces/${encodeURIComponent(workspaceId)}/members/${encodeURIComponent(userId)}`,
    request,
    { method: "DELETE" },
  );
}
