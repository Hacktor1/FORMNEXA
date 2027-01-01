"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Icon } from "../ui/icon";
import { SessionMenu } from "./session-menu";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";
import type { CreatorProfile, MeSession } from "../../lib/api";
import { clientFetchMyCreator } from "../../lib/client-api";

type SessionState = {
  session: MeSession | null;
  creator: CreatorProfile | null;
};

export function SessionActions({ locale }: { locale: Locale }) {
  const [revision, setRevision] = useState(0);
  const [state, setState] = useState<SessionState>({
    session: null,
    creator: null,
  });

  useEffect(() => {
    let cancelled = false;
    const refresh = () => setRevision((value) => value + 1);
    window.addEventListener("formnexa:creator-updated", refresh);

    fetch("/api/auth/session", { credentials: "include", cache: "no-store" })
      .then((response) => (response.ok ? response.json() : null))
      .then(async (data: MeSession | null) => {
        if (!data?.authenticated || !data.user) {
          if (!cancelled) {
            setState({ session: null, creator: null });
          }
          return;
        }

        try {
          const creator = await clientFetchMyCreator();
          if (!cancelled) {
            setState({ session: data, creator });
          }
        } catch {
          if (!cancelled) {
            setState({ session: data, creator: null });
          }
        }
      })
      .catch(() => {
        if (!cancelled) {
          setState({ session: null, creator: null });
        }
      });

    return () => {
      cancelled = true;
      window.removeEventListener("formnexa:creator-updated", refresh);
    };
  }, [revision]);

  if (!state.session?.authenticated || !state.session.user) {
    return <GuestActions locale={locale} />;
  }

  return (
    <SessionMenu
      locale={locale}
      session={state.session}
      creator={state.creator}
    />
  );
}

function GuestActions({ locale }: { locale: Locale }) {
  const t = getT(locale);

  return (
    <div className="flex items-center gap-1.5">
      <Link
        href={localizedPath("/login", locale)}
        className="inline-flex h-9 items-center rounded-md px-2.5 text-xs font-medium text-muted transition-colors hover:bg-surface-2 hover:text-foreground sm:px-3 sm:text-sm"
      >
        {t("auth.loginLink")}
      </Link>
      <Link
        href={localizedPath("/register", locale)}
        className="inline-flex h-9 items-center gap-1.5 rounded-md bg-accent px-3 text-xs font-medium text-accent-foreground shadow-sm transition-colors hover:bg-accent-strong sm:px-4 sm:text-sm"
      >
        <Icon name="plus" className="h-4 w-4" aria-hidden="true" />
        {t("auth.registerLink")}
      </Link>
    </div>
  );
}