import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import type { CreatorProfile, MeSession } from "../../lib/api";
import {
  getAccountMenuItems,
  SessionMenu,
} from "./session-menu";
import { getInitials } from "../../lib/initials";

const creator: CreatorProfile = {
  slug: "maker",
  display_name: "Maker",
  biography: null,
  profile_image_url: null,
  website: null,
  created_at: null,
  updated_at: null,
};

const session: MeSession = {
  authenticated: true,
  user: {
    id: 1,
    email: "maker@example.com",
    display_name: "Ada Lovelace",
    email_verified: true,
    is_active: true,
    created_at: "2026-01-01T00:00:00Z",
  },
  csrf_token: "csrf-token",
};

describe("account initials", () => {
  it("builds initials from a first and last name", () => {
    expect(getInitials("Ada Lovelace")).toBe("AL");
  });

  it("falls back to the first two characters for one name", () => {
    expect(getInitials("Ada")).toBe("AD");
  });

  it("handles an empty name", () => {
    expect(getInitials("   ")).toBe("?");
  });
});

describe("account menu items", () => {
  it("orders workspace, creator, settings and password for English", () => {
    const items = getAccountMenuItems({ locale: "en", creator });

    expect(items.map((item) => item.key)).toEqual([
      "workspace",
      "creator",
      "account",
      "password",
    ]);
    expect(items[0].href).toBe("/workspace");
    expect(items[1].href).toBe("/creator/maker");
    expect(items[2].href).toBe("/account");
    expect(items[3].href).toBe("/account/security");
    expect(items.map((item) => item.label)).toEqual([
      "My Workspace",
      "My Creator Profile",
      "Account Settings",
      "Change Password",
    ]);
  });

  it("offers creator setup when no profile exists and localizes Czech", () => {
    const items = getAccountMenuItems({ locale: "cs", creator: null });

    expect(items.map((item) => item.key)).toEqual([
      "workspace",
      "create-creator",
      "account",
      "password",
    ]);
    expect(items[1].href).toBe("/cs/creator/edit");
    expect(items[0].label).toBe("Můj pracovní prostor");
    expect(items[1].label).toBe("Vytvořit profil tvůrce");
    expect(items[2].label).toBe("Nastavení účtu");
    expect(items[3].label).toBe("Změna hesla");
  });
});

describe("SessionMenu trigger", () => {
  it("renders an accessible trigger with the user's display name and initials", () => {
    const html = renderToStaticMarkup(
      <SessionMenu locale="en" session={session} creator={creator} />,
    );

    expect(html).toContain("aria-haspopup=\"menu\"");
    expect(html).toContain("aria-expanded=\"false\"");
    expect(html).toContain("Ada Lovelace");
    expect(html).toContain("AL");
  });
});