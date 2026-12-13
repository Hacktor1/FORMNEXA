import { describe, expect, it, vi, afterEach } from "vitest";
import { NextRequest } from "next/server";
import { POST } from "./route";

const BOUNDARY = "----formnexaTestBoundary";
const MULTIPART = Buffer.from(
  `--${BOUNDARY}\r\n` +
    'Content-Disposition: form-data; name="file"; filename="model.stl"\r\n' +
    "Content-Type: model/stl\r\n\r\n" +
    "solid smoke\nfacet normal 0 0 1\nouter loop\nvertex 0 0 0\nvertex 1 0 0\nvertex 0 1 0\nendloop\nendfacet\nendsolid smoke\n" +
    `\r\n--${BOUNDARY}--\r\n`,
);

async function collectStream(stream: ReadableStream<Uint8Array>): Promise<Uint8Array> {
  const reader = stream.getReader();
  const chunks: Uint8Array[] = [];
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    chunks.push(value);
  }
  return new Uint8Array(chunks.flatMap((chunk) => Array.from(chunk)));
}

describe("generic API proxy", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("streams multipart uploads and preserves cookies, CSRF, query and boundary", async () => {
    const captured: { url: string; init: RequestInit & { duplex?: string } }[] = [];

    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, init: RequestInit) => {
        captured.push({ url, init });
        const bytes = await collectStream(init.body as ReadableStream<Uint8Array>);
        expect(new TextDecoder().decode(bytes)).toContain("endsolid smoke");
        return new Response(JSON.stringify({ ok: true }), {
          status: 201,
          headers: { "content-type": "application/json" },
        });
      }),
    );

    const request = new NextRequest(
      "http://localhost:3000/api/projects/me/project/assets?x=1",
      {
        method: "POST",
        headers: {
          "content-type": `multipart/form-data; boundary=${BOUNDARY}`,
          cookie: "session=abc; csrf=def",
          "x-csrf-token": "csrf-token",
        },
        body: MULTIPART,
        duplex: "half",
      },
    );

    const response = await POST(request, {
      params: Promise.resolve({ path: ["projects", "me", "project", "assets"] }),
    });

    expect(response.status).toBe(201);
    expect(captured).toHaveLength(1);
    expect(captured[0].url).toBe(
      "http://127.0.0.1:8000/api/projects/me/project/assets?x=1",
    );
    expect(captured[0].init.method).toBe("POST");
    expect(captured[0].init.duplex).toBe("half");
    expect(typeof captured[0].init.body).not.toBe("string");
    const headers = new Headers(captured[0].init.headers as HeadersInit);
    expect(headers.get("cookie")).toBe("session=abc; csrf=def");
    expect(headers.get("x-csrf-token")).toBe("csrf-token");
    expect(headers.get("content-type")).toContain(`boundary=${BOUNDARY}`);
    expect(headers.has("content-length")).toBe(false);
  });
});