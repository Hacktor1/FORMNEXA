import { NextResponse, type NextRequest } from "next/server";

const DEFAULT_API_BASE_URL = "http://127.0.0.1:8000";
const MODEL_DETAIL_PATH = /^\/(?:cs\/)?models\/([^/]+)$/;

function localeFromPath(pathname: string): "en" | "cs" {
  return pathname === "/cs" || pathname.startsWith("/cs/") ? "cs" : "en";
}

/**
 * Publishes the active locale to the RSC tree and keeps missing model URLs on a
 * real 404. The page also handles API/network errors as an error state, so the
 * proxy only needs to guarantee a proper 404 for a confirmed missing slug.
 */
export async function proxy(request: NextRequest) {
  const locale = localeFromPath(request.nextUrl.pathname);
  const headers = new Headers(request.headers);
  headers.set("x-formnexa-locale", locale);

  const match = MODEL_DETAIL_PATH.exec(request.nextUrl.pathname);
  if (!match) {
    return NextResponse.next({ request: { headers } });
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
        request: { headers },
      });
    }
  } catch {
    // Let the page render its error state when the API is unavailable.
  }

  return NextResponse.next({ request: { headers } });
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"],
};