"use client";

import { useSyncExternalStore } from "react";
import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";
import { getT } from "../../lib/i18n/dictionaries";
import { switchLocalePath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";

function subscribeToAnchor(notify: () => void) {
  window.addEventListener("hashchange", notify);
  return () => window.removeEventListener("hashchange", notify);
}

function releaseAnchor() {
  const { hash } = window.location;
  return /^#(?:guide-)?v[1-9][0-9]*$/.test(hash) ? hash : "";
}

export function LanguageSwitcher({ locale }: { locale: Locale }) {
  const t = getT(locale);
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const search = searchParams.toString();
  const anchor = useSyncExternalStore(subscribeToAnchor, releaseAnchor, () => "");
  const target = /\/projects\/[^/]+$/.test(pathname) ? anchor : "";
  const hrefEn = switchLocalePath(pathname, "en", search) + target;
  const hrefCs = switchLocalePath(pathname, "cs", search) + target;

  return (
    <nav
      aria-label={t("language.selector")}
      className="flex items-center gap-0.5 rounded-md border border-border bg-surface p-0.5"
    >
      <Link
        href={hrefEn}
        aria-current={locale === "en" ? "true" : undefined}
        className={
          locale === "en"
            ? "rounded px-2 py-1 text-xs font-medium text-foreground"
            : "rounded px-2 py-1 text-xs text-muted hover:text-foreground"
        }
        aria-label={t("language.english")}
      >
        EN
      </Link>
      <Link
        href={hrefCs}
        aria-current={locale === "cs" ? "true" : undefined}
        className={
          locale === "cs"
            ? "rounded px-2 py-1 text-xs font-medium text-foreground"
            : "rounded px-2 py-1 text-xs text-muted hover:text-foreground"
        }
        aria-label={t("language.czech")}
      >
        CS
      </Link>
    </nav>
  );
}