"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Icon } from "../ui/icon";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";

type Session = {
  authenticated: boolean;
  user?: { display_name: string };
};

export function SessionActions({ locale }: { locale: Locale }) {
  const t = getT(locale);
  const [session, setSession] = useState<Session | null | undefined>(undefined);

  useEffect(() => {
    let cancelled = false;

    fetch("/api/auth/session", { credentials: "include", cache: "no-store" })
      .then((response) => (response.ok ? response.json() : null))
      .then((data: Session | null) => {
        if (!cancelled) {
          setSession(data?.authenticated ? data : null);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setSession(null);
        }
      });

    return () => {
      cancelled = true;
    };
  }, []);

  if (!session?.authenticated) {
    return null;
  }

  return (
    <Link
      href={localizedPath("/workspace", locale)}
      className="hidden items-center gap-2 rounded-md border border-border bg-surface px-3 py-2 text-sm text-muted transition-colors hover:bg-surface-2 hover:text-foreground lg:inline-flex"
    >
      <Icon name="user" className="h-4 w-4" />
      <span>{t("nav.workspace")}</span>
      <span className="text-xs text-faint" aria-hidden="true">
        {session.user?.display_name
          ? `· ${session.user.display_name.slice(0, 1)}`
          : ""}
      </span>
    </Link>
  );
}