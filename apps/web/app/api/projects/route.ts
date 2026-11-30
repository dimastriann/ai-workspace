import { proxyWithCookies } from "@/lib/api";

export const dynamic = "force-dynamic";

export async function GET(request: Request) {
  const query = new URL(request.url).search;
  return proxyWithCookies(`/api/projects${query}`, request);
}

export async function POST(request: Request) {
  const body = await request.text();
  return proxyWithCookies("/api/projects", request, {
    method: "POST",
    body,
  });
}
