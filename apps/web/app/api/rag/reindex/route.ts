import { proxyWithCookies } from "@/lib/api";

export const dynamic = "force-dynamic";

export async function POST(request: Request) {
  const query = new URL(request.url).search;
  return proxyWithCookies(`/api/rag/reindex${query}`, request, { method: "POST" });
}
