import { proxyWithCookies } from "@/lib/api";

export const dynamic = "force-dynamic";

export async function GET(request: Request, context: { params: Promise<{ jobId: string }> }) {
  const { jobId } = await context.params;
  return proxyWithCookies(`/api/rag/reindex/${encodeURIComponent(jobId)}`, request);
}
