"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { Badge } from "../ui/badge";
import { ButtonLink } from "../ui/button-link";
import { Icon } from "../ui/icon";
import { cx } from "../../lib/cx";
import { getT, type MessageKey } from "../../lib/i18n/dictionaries";
import { localizedPath, localeFromPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";
import { LanguageSwitcher } from "./language-switcher";
import { SessionActions } from "./session-actions";

const futureItems: Array<{ key: string; labelKey: MessageKey }> = [
  { key: "collections", labelKey: "nav.collections" },
  { key: "creator", labelKey: "nav.creatorStudio" },
  { key: "assistant", labelKey: "nav.aiAssistant" },
];

function navLinkClass(active: boolean): string {
  return cx(
    "rounded-md px-3 py-2 text-sm transition-colors",
    active
      ? "bg-surface-2 text-foreground"
      : "text-muted hover:bg-surface-2 hover:text-foreground",
  );
}

export function SiteHeader({ locale }: { locale: Locale }) {
  const t = getT(locale);
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  useEffect(() => {
    setOpen(false);
  }, [pathname]);

  const { path } = localeFromPath(pathname);
  const homeHref = localizedPath("/", locale);
  const exploreHref = localizedPath("/explore", locale);
  const projectsHref = localizedPath("/projects", locale);
  const isHome = path === "/";
  const isExplore = path === "/explore";
  const isProjects = path === "/projects";

  return (
    <header className="sticky top-0 z-50 border-b border-border bg-bg/85 backdrop-blur">
      <div className="mx-auto flex h-16 w-full max-w-7xl items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
        <div className="flex items-center gap-3">
          <Link
            href={homeHref}
            aria-label={t("nav.brand")}
            className="flex items-center gap-3 rounded-md focus-visible:outline-none"
          >
            <span className="grid h-9 w-9 place-items-center rounded-lg bg-accent text-accent-foreground shadow-sm">
              <svg
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth={1.8}
                className="h-5 w-5"
                aria-hidden="true"
              >
                <path d="m12 3 8 4.5v9L12 21l-8-4.5v-9L12 3Z" />
                <path d="m4 7.5 8 4.5 8-4.5" />
                <path d="M12 12v9" />
              </svg>
            </span>
            <span className="hidden text-sm font-semibold tracking-tight min-[400px]:inline sm:text-base">
              FORMNEXA
            </span>
          </Link>
        </div>

        <nav
          aria-label={t("nav.main")}
          className="hidden items-center gap-1 lg:flex"
        >
          <Link
            href={homeHref}
            aria-current={isHome ? "page" : undefined}
            className={navLinkClass(isHome)}
          >
            {t("nav.home")}
          </Link>
          <Link
            href={exploreHref}
            aria-current={isExplore ? "page" : undefined}
            className={navLinkClass(isExplore)}
          >
            {t("nav.explore")}
          </Link>
          <Link
            href={projectsHref}
            aria-current={isProjects ? "page" : undefined}
            className={navLinkClass(isProjects)}
          >
            {t("nav.projects")}
          </Link>
          <span className="mx-2 h-5 w-px bg-border" aria-hidden="true" />
          {futureItems.map((item) => (
            <button
              key={item.key}
              type="button"
              disabled
              title={t("nav.comingSoon")}
              className="inline-flex items-center gap-2 rounded-md px-3 py-2 text-sm text-faint hover:bg-surface-2 disabled:cursor-not-allowed"
            >
              {t(item.labelKey)}
              <Badge tone="neutral" className="px-1.5 py-0.5 text-[10px]">
                {t("nav.comingSoon")}
              </Badge>
            </button>
          ))}
        </nav>

        <div className="flex items-center gap-2">
          <SessionActions locale={locale} />
          <LanguageSwitcher locale={locale} />
          <div className="hidden lg:block">
            <ButtonLink href={exploreHref} variant="primary" size="sm">
              {t("nav.explore")}
            </ButtonLink>
          </div>
          <button
            type="button"
            onClick={() => setOpen((value) => !value)}
            aria-expanded={open}
            aria-controls="mobile-navigation"
            aria-label={open ? t("nav.closeMenu") : t("nav.openMenu")}
            className="inline-flex h-10 w-10 items-center justify-center rounded-md border border-border bg-surface text-foreground lg:hidden"
          >
            <Icon name={open ? "x" : "menu"} className="h-5 w-5" />
          </button>
        </div>
      </div>

      {open ? (
        <div
          id="mobile-navigation"
          className="border-t border-border bg-bg px-4 pb-4 pt-2 lg:hidden"
        >
          <nav aria-label={t("nav.mobile")} className="flex flex-col gap-1">
            <Link
              href={homeHref}
              onClick={() => setOpen(false)}
              aria-current={isHome ? "page" : undefined}
              className={cx(
                "rounded-md px-3 py-2.5 text-sm",
                isHome
                  ? "bg-surface-2 text-foreground"
                  : "text-muted hover:bg-surface-2 hover:text-foreground",
              )}
            >
              {t("nav.home")}
            </Link>
            <Link
              href={exploreHref}
              onClick={() => setOpen(false)}
              aria-current={isExplore ? "page" : undefined}
              className={cx(
                "rounded-md px-3 py-2.5 text-sm",
                isExplore
                  ? "bg-surface-2 text-foreground"
                  : "text-muted hover:bg-surface-2 hover:text-foreground",
              )}
            >
              {t("nav.explore")}
            </Link>
            <Link
              href={projectsHref}
              onClick={() => setOpen(false)}
              aria-current={isProjects ? "page" : undefined}
              className={cx(
                "rounded-md px-3 py-2.5 text-sm",
                isProjects
                  ? "bg-surface-2 text-foreground"
                  : "text-muted hover:bg-surface-2 hover:text-foreground",
              )}
            >
              {t("nav.projects")}
            </Link>
            <div className="my-2 h-px bg-border" aria-hidden="true" />
            {futureItems.map((item) => (
              <button
                key={item.key}
                type="button"
                disabled
                title={t("nav.comingSoon")}
                className="flex w-full items-center justify-between gap-3 rounded-md px-3 py-2.5 text-left text-sm text-faint disabled:cursor-not-allowed"
              >
                {t(item.labelKey)}
                <Badge tone="neutral" className="px-1.5 py-0.5 text-[10px]">
                  {t("nav.comingSoon")}
                </Badge>
              </button>
            ))}
            <ButtonLink
              href={exploreHref}
              variant="primary"
              size="sm"
              onClick={() => setOpen(false)}
              className="mt-2 w-full"
            >
              {t("nav.browseModels")}
            </ButtonLink>
          </nav>
        </div>
      ) : null}
    </header>
  );
}