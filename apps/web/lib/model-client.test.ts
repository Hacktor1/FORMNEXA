import { beforeEach, describe, expect, it, vi } from "vitest";
import type { OwnerModelDetail } from "./api";
import {
  clientCreateModel,
  clientDeleteModelFile,
  clientUpdateModel,
  clientUploadModelFile,
} from "./client-api";

const owner = {
  id: 1,
  slug: "model-1",
  title: "Model 1",
  description: "Description",
  category: "Box",
  author: "Maker",
  license: {
    name: "CC BY 4.0",
    commercial_use: true,
    modification_allowed: true,
    attribution_required: true,
    source_url: null,
  },
  thumbnail: null,
  preview_file: null,
  status: "draft",
  visibility: "private",
  files: [],
  preview3d: {
    supported_formats: ["glb", "gltf"],
    format: null,
    url: null,
  },
  created_at: "2026-12-01T10:00:00Z",
  updated_at: "2026-12-02T10:00:00Z",
} as OwnerModelDetail;

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("model API client", () => {
  beforeEach(() => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input);
        if (url === "/api/auth/session") {
          return jsonResponse({ authenticated: true, csrf_token: "csrf" });
        }
        if (url === "/api/models/me" && init?.method === "POST") {
          return jsonResponse(owner, 201);
        }
        if (url === "/api/models/me/model-1" && init?.method === "PATCH") {
          return jsonResponse(owner);
        }
        if (url === "/api/models/me/model-1/files/7" && init?.method === "DELETE") {
          return new Response(null, { status: 204 });
        }
        return jsonResponse({ detail: "Unexpected request" }, 404);
      }),
    );
  });

  it("trims and normalizes model create/update payloads", async () => {
    await clientCreateModel({
      title: "  Desk organizer  ",
      slug: "   ",
      description: "   ",
      category_id: null,
      license_id: null,
    });

    const createCall = vi.mocked(fetch).mock.calls.find(
      ([, init]) => init?.method === "POST",
    );
    expect(JSON.parse(String(createCall?.[1]?.body))).toEqual({
      title: "Desk organizer",
      description: null,
      category_id: null,
      license_id: null,
    });

    await clientUpdateModel("model-1", {
      title: "  Updated  ",
      description: "   ",
      category_id: 3,
      license_id: 7,
    });

    const updateCall = vi.mocked(fetch).mock.calls.find(
      ([, init]) => init?.method === "PATCH",
    );
    expect(JSON.parse(String(updateCall?.[1]?.body))).toEqual({
      title: "Updated",
      description: null,
      category_id: 3,
      license_id: 7,
    });
  });

  it("deletes a model file with CSRF and no body", async () => {
    await clientDeleteModelFile("model-1", 7);

    const call = vi.mocked(fetch).mock.calls.find(
      ([, init]) => init?.method === "DELETE",
    );
    expect(call?.[0]).toBe("/api/models/me/model-1/files/7");
    expect(call?.[1]?.headers).toMatchObject({
      Accept: "application/json",
      "X-CSRF-Token": "csrf",
    });
  });

  it("uploads with CSRF, the correct form field and progress", async () => {
    type UploadState = {
      url: string;
      headers: Record<string, string>;
      form: FormData | null;
      upload: { onprogress: ((event: ProgressEvent) => void) | null };
      status: number;
      responseText: string;
      onload: (() => void) | null;
      onerror: (() => void) | null;
    };

    const requests: UploadState[] = [];
    class FakeXMLHttpRequest {
      url = "";
      headers: Record<string, string> = {};
      form: FormData | null = null;
      upload = { onprogress: null as ((event: ProgressEvent) => void) | null };
      status = 0;
      responseText = "";
      onload: (() => void) | null = null;
      onerror: (() => void) | null = null;

      open(_method: string, url: string): void {
        this.url = url;
      }

      setRequestHeader(name: string, value: string): void {
        this.headers[name] = value;
      }

      send(form: FormData): void {
        this.form = form;
        requests.push(this as unknown as UploadState);
      }
    }

    vi.stubGlobal("XMLHttpRequest", FakeXMLHttpRequest);
    const progress = vi.fn();

    const promise = clientUploadModelFile(
      "model 1",
      new File(["glb"], "part.glb", {
        type: "model/gltf-binary",
      }),
      "primary",
      progress,
    );

    await vi.waitFor(() => expect(requests).toHaveLength(1));
    expect(requests).toHaveLength(1);
    const request = requests[0];
    expect(request.url).toBe(
      "/api/models/me/model%201/files?purpose=primary",
    );
    expect(request.headers).toMatchObject({
      Accept: "application/json",
      "X-CSRF-Token": "csrf",
    });
    expect(request.headers["Content-Type"]).toBeUndefined();
    expect(request.form?.get("file")).toBeInstanceOf(File);

    request.upload.onprogress?.({
      lengthComputable: true,
      loaded: 42,
      total: 100,
    } as ProgressEvent);
    expect(progress).toHaveBeenCalledWith(42);

    request.status = 201;
    request.responseText = JSON.stringify(owner);
    request.onload?.();
    await expect(promise).resolves.toEqual(owner);
  });

  it("maps upload 413 responses to ApiError with server detail", async () => {
    class FailingXMLHttpRequest {
      upload = { onprogress: null };
      status = 413;
      responseText = JSON.stringify({ detail: "File is too large." });
      onload: (() => void) | null = null;
      onerror: (() => void) | null = null;

      open(_method: string, _url: string): void {}
      setRequestHeader(_name: string, _value: string): void {}
      send(_form: FormData): void {
        this.onload?.();
      }
    }

    vi.stubGlobal("XMLHttpRequest", FailingXMLHttpRequest);
    await expect(
      clientUploadModelFile(
        "model-1",
        new File(["x"], "part.stl"),
        "primary",
      ),
    ).rejects.toMatchObject({ status: 413, message: "File is too large." });
  });
});