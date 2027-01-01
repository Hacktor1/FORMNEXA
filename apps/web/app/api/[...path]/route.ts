import type { NextRequest } from "next/server";

const API_BASE_URL =
  process.env.API_BASE_URL?.trim() || "http://127.0.0.1:8000";

async function proxy(request: NextRequest, path: string[]) {
  const url = `${API_BASE_URL}/api/${path.join("/")}${request.nextUrl.search}`;
  const headers = new Headers(request.headers);
  headers.set("accept", "application/json");
  for (const name of ["host", "forwarded", "x-real-ip", "x-forwarded-for", "x-forwarded-host", "x-forwarded-proto"]) {
    headers.delete(name);
  }
  headers.delete("connection");
  headers.delete("content-length");
  headers.delete("transfer-encoding");

  const hasBody = !["GET", "HEAD"].includes(request.method);
  const body = hasBody ? request.body : undefined;

  const upstream = await fetch(url, {
    method: request.method,
    headers,
    body,
    // Node's undici requires this when forwarding a ReadableStream as the
    // body.  This streams multipart uploads instead of buffering them.
    duplex: "half",
    cache: "no-store",
    redirect: "manual",
  } as RequestInit & { duplex?: "half" });

  const responseHeaders = new Headers();
  upstream.headers.forEach((value, key) => {
    if (
      !["content-encoding", "content-length", "transfer-encoding"].includes(key)
    ) {
      responseHeaders.set(key, value);
    }
  });

  return new Response(upstream.body, {
    status: upstream.status,
    headers: responseHeaders,
  });
}

type RouteContext = { params: Promise<{ path: string[] }> };

export async function GET(request: NextRequest, context: RouteContext) {
  const { path } = await context.params;
  return proxy(request, path);
}

export async function POST(request: NextRequest, context: RouteContext) {
  const { path } = await context.params;
  return proxy(request, path);
}

export async function PATCH(request: NextRequest, context: RouteContext) {
  const { path } = await context.params;
  return proxy(request, path);
}

export async function PUT(request: NextRequest, context: RouteContext) {
  const { path } = await context.params;
  return proxy(request, path);
}

export async function DELETE(request: NextRequest, context: RouteContext) {
  const { path } = await context.params;
  return proxy(request, path);
}