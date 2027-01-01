import type { NextRequest } from "next/server";

/**
 * Streaming proxy for authenticated creator model routes.
 *
 * Uploads must not be buffered as text (the generic `/api/[...path]` proxy does
 * that) and the browser must retain the multipart boundary. The request body
 * is forwarded as a stream with the original headers, including the session
 * cookie and CSRF token. The internal API URL never reaches the browser.
 */

const API_BASE_URL = process.env.API_BASE_URL?.trim() || "http://127.0.0.1:8000";

function apiUrl(path: string[], search: string): string {
  const encoded = path.map((segment) => encodeURIComponent(segment)).join("/");
  return `${API_BASE_URL}/api/models/me/${encoded}${search}`;
}

async function proxy(
  request: NextRequest,
  path: string[],
): Promise<Response> {
  const headers = new Headers(request.headers);
  for (const name of ["host", "forwarded", "x-real-ip", "x-forwarded-for", "x-forwarded-host", "x-forwarded-proto"]) {
    headers.delete(name);
  }
  headers.delete("connection");
  headers.delete("content-length");
  headers.delete("transfer-encoding");

  const hasBody = request.method !== "GET" && request.method !== "HEAD";
  const upstream = await fetch(apiUrl(path, request.nextUrl.search), {
    method: request.method,
    headers,
    body: hasBody ? request.body : undefined,
    // Node's undici requires this when forwarding a ReadableStream as the body.
    duplex: "half",
    cache: "no-store",
    redirect: "manual",
  } as RequestInit & { duplex?: "half" });

  const responseHeaders = new Headers(upstream.headers);
  responseHeaders.delete("content-encoding");
  responseHeaders.delete("transfer-encoding");

  if (!upstream.body) {
    return new Response(null, {
      status: upstream.status,
      statusText: upstream.statusText,
      headers: responseHeaders,
    });
  }

  return new Response(upstream.body, {
    status: upstream.status,
    statusText: upstream.statusText,
    headers: responseHeaders,
  });
}

export async function GET(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> },
) {
  const { path } = await context.params;
  return proxy(request, path);
}

export async function POST(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> },
) {
  const { path } = await context.params;
  return proxy(request, path);
}

export async function PATCH(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> },
) {
  const { path } = await context.params;
  return proxy(request, path);
}

export async function DELETE(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> },
) {
  const { path } = await context.params;
  return proxy(request, path);
}