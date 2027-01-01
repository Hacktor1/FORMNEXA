import { NextResponse, type NextRequest } from "next/server";

const DEFAULT_API_BASE_URL = "http://127.0.0.1:8000";

/**
 * Browser-facing auth endpoints. The API remains the source of truth for
 * cookies and session handling; this route only forwards the request and the
 * response (including Set-Cookie) between the web origin and the API.
 */
async function forward(
  request: NextRequest,
  { params }: { params: Promise<{ path: string[] }> },
) {
  const { path } = await params;
  const apiBaseUrl = process.env.API_BASE_URL?.trim() || DEFAULT_API_BASE_URL;
  const target = new URL(
    `/api/auth/${path.join("/")}${request.nextUrl.search}`,
    apiBaseUrl,
  );

  const headers = new Headers(request.headers);
  for (const name of ["host", "forwarded", "x-real-ip", "x-forwarded-for", "x-forwarded-host", "x-forwarded-proto"]) {
    headers.delete(name);
  }
  headers.delete("content-length");
  headers.delete("accept-encoding");

  const hasBody = !["GET", "HEAD", "OPTIONS"].includes(request.method);
  const body = hasBody ? await request.text() : undefined;
  let response: Response;
  try {
    response = await fetch(target, {
      method: request.method,
      headers,
      body,
      cache: "no-store",
      redirect: "manual",
    });
  } catch {
    return NextResponse.json(
      { detail: "Authentication service is unavailable" },
      { status: 502 },
    );
  }

  const responseHeaders = new Headers();
  for (const [key, value] of response.headers) {
    const lowerKey = key.toLowerCase();
    if (lowerKey === "set-cookie" || lowerKey === "content-encoding" || lowerKey === "content-length") {
      continue;
    }
    responseHeaders.set(key, value);
  }
  const fallbackCookie = response.headers.get("set-cookie");
  const setCookies = response.headers.getSetCookie
    ? response.headers.getSetCookie()
    : fallbackCookie
      ? [fallbackCookie]
      : [];
  for (const cookie of setCookies) {
    responseHeaders.append("set-cookie", cookie);
  }

  return new NextResponse(response.body, {
    status: response.status,
    headers: responseHeaders,
  });
}

export { forward as GET, forward as POST, forward as PUT, forward as PATCH, forward as DELETE };