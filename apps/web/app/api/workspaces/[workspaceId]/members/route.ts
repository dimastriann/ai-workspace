import { proxyWithCookies } from "@/lib/api";

export const dynamic = "force-dynamic";

export async function GET(request: Request, context: { params: Promise<{ workspaceId: string }> }) {
  const { workspaceId } = await context.params;
  return proxyWithCookies(`/api/workspaces/${encodeURIComponent(workspaceId)}/members`, request);
}

export async function POST(
  request: Request,
  context: { params: Promise<{ workspaceId: string }> },
) {
  const { workspaceId } = await context.params;
  const body = await request.text();
  return proxyWithCookies(`/api/workspaces/${encodeURIComponent(workspaceId)}/members`, request, {
    method: "POST",
    body,
  });
}
