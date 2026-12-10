import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { CreatorProfile } from "../../lib/api";

const {
  getServerSession,
  fetchMyCreator,
  redirectTo,
} = vi.hoisted(() => {
  const redirectTo = vi.fn((url: string) => {
    throw new Error(`NEXT_REDIRECT:${url}`);
  });

  return {
    getServerSession: vi.fn(),
    fetchMyCreator: vi.fn(),
    redirectTo,
  };
});

vi.mock("next/navigation", () => ({
  redirect: redirectTo,
  useRouter: () => ({
    push: vi.fn(),
    replace: vi.fn(),
    refresh: vi.fn(),
    back: vi.fn(),
    forward: vi.fn(),
    prefetch: vi.fn(),
  }),
}));

vi.mock("../../lib/server-api", () => ({
  getServerSession,
  fetchMyCreator,
}));

import ENNewProjectRoute from "./projects/new/page";
import CSNewProjectRoute from "../cs/workspace/projects/new/page";

const creator: CreatorProfile = {
  slug: "maker",
  display_name: "Maker",
  biography: null,
  profile_image_url: null,
  website: null,
  created_at: "2026-01-01T00:00:00Z",
  updated_at: "2026-02-01T00:00:00Z",
};

const authenticatedSession = {
  authenticated: true,
  user: {
    id: 1,
    email: "maker@example.com",
    display_name: "Maker",
    email_verified: true,
    is_active: true,
    created_at: "2026-01-01T00:00:00Z",
  },
  csrf_token: "csrf-token",
};

type NewProjectRoute = typeof ENNewProjectRoute;

async function renderRoute(
  route: NewProjectRoute,
  options: {
    session?: typeof authenticatedSession | null;
    creator?: CreatorProfile | null;
  },
): Promise<{ html?: string; redirectUrl?: string }> {
  getServerSession.mockResolvedValue(
    options.session === undefined ? authenticatedSession : options.session,
  );
  fetchMyCreator.mockResolvedValue(
    options.creator === undefined ? creator : options.creator,
  );

  try {
    const element = await route();
    return { html: renderToStaticMarkup(element) };
  } catch (error) {
    const message = (error as Error).message;
    if (message.startsWith("NEXT_REDIRECT:")) {
      return { redirectUrl: message.slice("NEXT_REDIRECT:".length) };
    }
    throw error;
  }
}

beforeEach(() => {
  vi.clearAllMocks();
});

describe("New project route Creator-profile guard", () => {
  it("redirects an anonymous English user to login with the path preserved", async () => {
    const result = await renderRoute(ENNewProjectRoute, {
      session: null,
    });

    expect(result.redirectUrl).toBe(
      "/login?next=%2Fworkspace%2Fprojects%2Fnew",
    );
    expect(result.html).toBeUndefined();
    expect(fetchMyCreator).not.toHaveBeenCalled();
  });

  it("redirects an anonymous Czech user to login with the locale and path preserved", async () => {
    const result = await renderRoute(CSNewProjectRoute, {
      session: null,
    });

    expect(result.redirectUrl).toBe(
      "/cs/login?next=%2Fcs%2Fworkspace%2Fprojects%2Fnew",
    );
    expect(result.html).toBeUndefined();
    expect(fetchMyCreator).not.toHaveBeenCalled();
  });

  it("renders the project form for an English account with a Creator profile", async () => {
    const result = await renderRoute(ENNewProjectRoute, {
      session: authenticatedSession,
      creator,
    });

    expect(result.redirectUrl).toBeUndefined();
    expect(result.html).toContain("New project");
    expect(result.html).toContain('name="title"');
    expect(result.html).toContain('name="slug"');
  });

  it("renders the project form for a Czech account with a Creator profile", async () => {
    const result = await renderRoute(CSNewProjectRoute, {
      session: authenticatedSession,
      creator,
    });

    expect(result.redirectUrl).toBeUndefined();
    expect(result.html).toContain("Nový projekt");
    expect(result.html).toContain('name="title"');
    expect(result.html).toContain('name="slug"');
  });

  it("redirects an English account without a Creator profile to creator setup", async () => {
    const result = await renderRoute(ENNewProjectRoute, {
      session: authenticatedSession,
      creator: null,
    });

    expect(result.redirectUrl).toBe("/creator/edit");
    expect(result.html).toBeUndefined();
    expect(result.html ?? "").not.toContain('name="title"');
  });

  it("redirects a Czech account without a Creator profile to localized creator setup", async () => {
    const result = await renderRoute(CSNewProjectRoute, {
      session: authenticatedSession,
      creator: null,
    });

    expect(result.redirectUrl).toBe("/cs/creator/edit");
    expect(result.html).toBeUndefined();
    expect(result.html ?? "").not.toContain('name="title"');
  });
});