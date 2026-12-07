import { NextResponse, type NextRequest } from "next/server";

const DEFAULT_API_BASE_URL = "http://127.0.0.1:8000";

/**
 * Guard model detail pages: the page itself renders a 404 UI, but the
 * middleware makes sure a real, missing slug also returns a 404 status to
 * crawlers and users instead of a 200 with an error body.
 */
export async function middleware(request: NextRequest) {
  const match = /^\/models\/([^/]+)$/.exec(request.nextUrl.pathname);
  if (!match) {
    return NextResponse.next();
  }

  const slug = decodeURIComponent(match[1]);
  const apiBaseUrl = process.env.API_BASE_URL?.trim() || DEFAULT_API_BASE_URL;

  try {
    const response = await fetch(
      `${apiBaseUrl}/api/models/${encodeURIComponent(slug)}`,
      {
        cache: "no-store",
        headers: { Accept: "application/json" },
      },
    );

    if (response.status === 404) {
      return NextResponse.rewrite(new URL("/404", request.url), {
        status: 404,
      });
    }
  } catch {
    // If the API is temporarily unavailable, let the page render its own
    // error state rather than returning a misleading 404.
  }

  return NextResponse.next();
}

export const config = {
  matcher: "/models/:path*",
};