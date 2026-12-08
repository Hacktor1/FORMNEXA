import Link from "next/link";
import { Badge } from "../ui/badge";
import { getT, type MessageKey } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";

const productLinks: Array<{ labelKey: MessageKey }> = [
  { labelKey: "nav.home" },
  { labelKey: "nav.explore" },
];

const preparedItems: Array<{ labelKey: MessageKey }> = [
  { labelKey: "nav.collections" },
  { labelKey: "nav.creatorStudio" },
  { labelKey: "nav.aiAssistant" },
];

export function SiteFooter({ locale }: { locale: Locale }) {
  const t = getT(locale);

  return (
    <footer className="border-t border-border bg-surface/60">
      <div className="mx-auto w-full max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="grid gap-8 md:grid-cols-[1.2fr_1fr_1fr]">
          <div>
            <div className="flex items-center gap-3">
              <span className="grid h-9 w-9 place-items-center rounded-lg bg-accent text-accent-foreground">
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
              <span className="text-sm font-semibold tracking-tight">FORMNEXA</span>
            </div>
            <p className="text-small mt-3 max-w-sm">{t("footer.description")}</p>
            <p className="text-meta mt-3">{t("footer.phase")}</p>
          </div>

          <div>
            <h2 className="text-eyebrow">{t("footer.product")}</h2>
            <ul className="mt-3 space-y-2 text-sm">
              {productLinks.map((link) => (
                <li key={link.labelKey}>
                  <Link
                    href={
                      link.labelKey === "nav.home"
                        ? localizedPath("/", locale)
                        : localizedPath("/explore", locale)
                    }
                    className="text-muted transition-colors hover:text-foreground"
                  >
                    {t(link.labelKey)}
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          <div>
            <h2 className="text-eyebrow">{t("footer.prepared")}</h2>
            <ul className="mt-3 space-y-2 text-sm text-faint">
              {preparedItems.map((item) => (
                <li key={item.labelKey} className="flex items-center gap-2">
                  {t(item.labelKey)}
                  <Badge tone="neutral" className="px-1.5 py-0.5 text-[10px]">
                    {t("nav.comingSoon")}
                  </Badge>
                </li>
              ))}
            </ul>
          </div>
        </div>

        <div className="mt-8 flex flex-col gap-2 border-t border-border pt-5 text-xs text-faint sm:flex-row sm:items-center sm:justify-between">
          <p>{t("footer.copyright")}</p>
          <p>{t("footer.stack")}</p>
        </div>
      </div>
    </footer>
  );
}