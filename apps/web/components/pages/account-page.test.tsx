import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, describe, expect, it, vi } from "vitest";

const { requireSessionMock } = vi.hoisted(() => ({
  requireSessionMock: vi.fn(),
}));

vi.mock("../../lib/workspace-auth", () => ({
  requireSession: requireSessionMock,
}));

import { AccountPage } from "./account-page";
import { AccountSecurityPage } from "./account-security-page";

function session(emailVerified = true, active = true) {
  return {
    authenticated: true,
    user: {
      id: 1,
      email: "maker@example.com",
      display_name: "Ada Lovelace",
      email_verified: emailVerified,
      is_active: active,
      created_at: "2026-01-01T00:00:00Z",
    },
    csrf_token: "csrf-token",
  };
}

beforeEach(() => {
  requireSessionMock.mockReset();
});

describe("AccountPage", () => {
  it("renders a verified EN profile as read-only with security and sign-out", async () => {
    requireSessionMock.mockResolvedValue(session(true, true));

    const html = renderToStaticMarkup(await AccountPage({ locale: "en" }));

    expect(html).toContain("Account settings");
    expect(html).toContain("Ada Lovelace");
    expect(html).toContain("maker@example.com");
    expect(html).toContain("Email verified");
    expect(html).toContain("Active");
    expect(html).toContain("Read-only");
    expect(html).toContain("Change password");
    expect(html).toContain("Sign out");
    expect(html).not.toContain("Resend verification email");
  });

  it("renders an unverified CS profile with a resend action", async () => {
    requireSessionMock.mockResolvedValue(session(false, true));

    const html = renderToStaticMarkup(await AccountPage({ locale: "cs" }));

    expect(html).toContain("Nastavení účtu");
    expect(html).toContain("Ada Lovelace");
    expect(html).toContain("E-mail neověřen");
    expect(html).toContain("Znovu odeslat ověřovací e-mail");
    expect(html).toContain("Ověřte adresu");
  });

  it("warns when the account is inactive", async () => {
    requireSessionMock.mockResolvedValue(session(true, false));

    const html = renderToStaticMarkup(await AccountPage({ locale: "en" }));

    expect(html).toContain("Inactive");
    expect(html).toContain("is inactive");
  });
});

describe("AccountSecurityPage", () => {
  it("renders the password change form in EN with minimum length hints", async () => {
    requireSessionMock.mockResolvedValue(session());

    const html = renderToStaticMarkup(
      await AccountSecurityPage({ locale: "en" }),
    );

    expect(html).toContain("Change Password");
    expect(html).toContain("Current password");
    expect(html).toContain("New password");
    expect(html).toContain("Confirm new password");
    expect(html).toContain("minLength=\"12\"");
    expect(html).toContain("Back to Account Settings");
  });

  it("renders the password change form in CS", async () => {
    requireSessionMock.mockResolvedValue(session());

    const html = renderToStaticMarkup(
      await AccountSecurityPage({ locale: "cs" }),
    );

    expect(html).toContain("Změna hesla");
    expect(html).toContain("Aktuální heslo");
    expect(html).toContain("Nové heslo");
    expect(html).toContain("Potvrzení nového hesla");
    expect(html).toContain("minLength=\"12\"");
  });
});