"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import type { KeyboardEvent as ReactKeyboardEvent } from "react";
import { Icon, type IconName } from "../ui/icon";
import { clientLogout } from "../../lib/client-api";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";
import type { CreatorProfile, MeSession } from "../../lib/api";
import { getInitials } from "../../lib/initials";

export type AccountMenuItem = {
  key: string;
  label: string;
  href: string;
  icon: IconName;
};

export function getAccountMenuItems({
  locale,
  creator,
}: {
  locale: Locale;
  creator: CreatorProfile | null;
}): AccountMenuItem[] {
  const t = getT(locale);

  return [
    {
      key: "workspace",
      label: t("account.menu.myWorkspace"),
      href: localizedPath("/workspace", locale),
      icon: "grid",
    },
    creator
      ? {
          key: "creator",
          label: t("account.menu.creatorProfile"),
          href: localizedPath(`/creator/${creator.slug}`, locale),
          icon: "user",
        }
      : {
          key: "create-creator",
          label: t("account.menu.createCreatorProfile"),
          href: localizedPath("/creator/edit", locale),
          icon: "plus",
        },
    {
      key: "account",
      label: t("account.menu.accountSettings"),
      href: localizedPath("/account", locale),
      icon: "pencil",
    },
    {
      key: "password",
      label: t("account.menu.changePassword"),
      href: localizedPath("/account/security", locale),
      icon: "key",
    },
  ];
}

type SessionMenuProps = {
  locale: Locale;
  session: MeSession;
  creator: CreatorProfile | null;
};

export function SessionMenu({
  locale,
  session,
  creator,
}: SessionMenuProps) {
  const t = getT(locale);
  const [open, setOpen] = useState(false);
  const [logoutError, setLogoutError] = useState<string | null>(null);
  const [loggingOut, setLoggingOut] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);

  const user = session.user;
  const displayName = user?.display_name ?? "Account";
  const email = user?.email ?? "";

  useEffect(() => {
    if (!open) {
      return;
    }

    function handlePointerDown(event: PointerEvent) {
      if (!containerRef.current?.contains(event.target as Node)) {
        setOpen(false);
      }
    }

    function handleDocumentKeyDown(event: globalThis.KeyboardEvent) {
      if (event.key === "Escape") {
        event.preventDefault();
        setOpen(false);
        triggerRef.current?.focus();
      }
    }

    document.addEventListener("pointerdown", handlePointerDown);
    document.addEventListener("keydown", handleDocumentKeyDown);

    const focusTimer = window.setTimeout(() => {
      menuRef.current?.querySelector<HTMLElement>("[role='menuitem']")?.focus();
    }, 0);

    return () => {
      document.removeEventListener("pointerdown", handlePointerDown);
      document.removeEventListener("keydown", handleDocumentKeyDown);
      window.clearTimeout(focusTimer);
    };
  }, [open]);

  function handleMenuKeyDown(event: ReactKeyboardEvent<HTMLDivElement>) {
    const items = Array.from(
      menuRef.current?.querySelectorAll<HTMLElement>("[role='menuitem']") ?? [],
    );
    if (items.length === 0) {
      return;
    }

    const currentIndex = items.indexOf(document.activeElement as HTMLElement);

    switch (event.key) {
      case "ArrowDown":
        event.preventDefault();
        items[(currentIndex + 1) % items.length]?.focus();
        break;
      case "ArrowUp":
        event.preventDefault();
        items[(currentIndex - 1 + items.length) % items.length]?.focus();
        break;
      case "Home":
        event.preventDefault();
        items[0]?.focus();
        break;
      case "End":
        event.preventDefault();
        items[items.length - 1]?.focus();
        break;
      case "Escape":
        event.preventDefault();
        setOpen(false);
        triggerRef.current?.focus();
        break;
      case "Tab":
        setOpen(false);
        break;
      default:
        break;
    }
  }

  async function handleLogout() {
    setLogoutError(null);
    setLoggingOut(true);

    try {
      await clientLogout();
      window.location.assign(localizedPath("/", locale));
    } catch (caught) {
      setLoggingOut(false);
      if ((caught as { status?: number }).status === 401) {
        window.location.assign(localizedPath("/", locale));
        return;
      }
      setLogoutError(t("account.logoutError"));
    }
  }

  return (
    <div ref={containerRef} className="relative">
      <button
        ref={triggerRef}
        type="button"
        onClick={() => {
          setOpen((value) => !value);
          setLogoutError(null);
        }}
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls="account-menu"
        aria-label={`${displayName} — ${t("account.menu")}`}
        className="inline-flex h-10 items-center gap-2 rounded-md border border-border bg-surface px-2 text-sm text-foreground transition-colors hover:bg-surface-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/60"
      >
        <span
          className="grid h-7 w-7 place-items-center rounded-full bg-accent/15 text-xs font-semibold text-accent-strong"
          aria-hidden="true"
        >
          {getInitials(displayName)}
        </span>
        <span className="hidden max-w-[9rem] truncate sm:inline">
          {displayName}
        </span>
        <Icon
          name={open ? "x" : "chevron-down"}
          className="h-4 w-4 text-muted"
        />
      </button>

      {open ? (
        <div
          ref={menuRef}
          id="account-menu"
          role="menu"
          aria-label={t("account.menu")}
          onKeyDown={handleMenuKeyDown}
          className="fixed right-4 top-14 sm:absolute sm:right-0 sm:top-full mt-2 w-72 max-w-[calc(100vw-2rem)] rounded-xl border border-border bg-surface p-1.5 shadow-lg"
        >
          <div className="px-3 py-2">
            <p className="truncate text-sm font-medium">{displayName}</p>
            <p className="truncate text-xs text-muted">{email}</p>
          </div>
          <div className="my-1 h-px bg-border" aria-hidden="true" />

          {getAccountMenuItems({ locale, creator }).map((item) => (
            <Link
              key={item.key}
              role="menuitem"
              href={item.href}
              onNavigate={() => setOpen(false)}
              className="flex items-center gap-2 rounded-md px-3 py-2 text-sm text-foreground transition-colors hover:bg-surface-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/60"
            >
              <Icon name={item.icon} className="h-4 w-4 text-muted" />
              {item.label}
            </Link>
          ))}

          <div className="my-1 h-px bg-border" aria-hidden="true" />

          <button
            role="menuitem"
            type="button"
            onClick={handleLogout}
            disabled={loggingOut}
            className="flex w-full items-center gap-2 rounded-md px-3 py-2 text-left text-sm text-danger transition-colors hover:bg-danger/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/60 disabled:opacity-50"
          >
            <Icon name="logout" className="h-4 w-4" />
            {loggingOut ? t("account.loading") : t("account.menu.logout")}
          </button>

          {logoutError ? (
            <p role="alert" className="px-3 pb-2 text-xs text-danger">
              {logoutError}
            </p>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}