import { proxyFile } from "@/lib/api";

export const dynamic = "force-dynamic";

export async function GET(request: Request, context: { params: Promise<{ sessionId: string }> }) {
  const { sessionId } = await context.params;
  return proxyFile(`/api/chat/sessions/${encodeURIComponent(sessionId)}/export`, request);
}
