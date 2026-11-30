import { proxyWithCookies } from "@/lib/api";

export const dynamic = "force-dynamic";

export async function PATCH(request: Request, context: { params: Promise<{ projectId: string }> }) {
  const { projectId } = await context.params;
  const body = await request.text();
  return proxyWithCookies(`/api/projects/${encodeURIComponent(projectId)}`, request, {
    method: "PATCH",
    body,
  });
}

export async function DELETE(
  request: Request,
  context: { params: Promise<{ projectId: string }> },
) {
  const { projectId } = await context.params;
  return proxyWithCookies(`/api/projects/${encodeURIComponent(projectId)}`, request, {
    method: "DELETE",
  });
}
