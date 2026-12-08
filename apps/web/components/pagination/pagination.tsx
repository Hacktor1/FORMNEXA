import Link from "next/link";
import { cx } from "../../lib/cx";
import { getT } from "../../lib/i18n/dictionaries";
import { DEFAULT_LOCALE, type Locale } from "../../lib/i18n/types";

type PaginationProps = {
  page: number;
  totalPages: number;
  buildHref: (page: number) => string;
  locale?: Locale;
};

function pageItems(totalPages: number, page: number): Array<number | "ellipsis"> {
  if (totalPages <= 7) {
    return Array.from({ length: totalPages }, (_, index) => index + 1);
  }

  const items: Array<number | "ellipsis"> = [1];
  const start = Math.max(2, page - 1);
  const end = Math.min(totalPages - 1, page + 1);
  if (start > 2) {
    items.push("ellipsis");
  }
  for (let current = start; current <= end; current += 1) {
    items.push(current);
  }
  if (end < totalPages - 1) {
    items.push("ellipsis");
  }
  items.push(totalPages);
  return items;
}

const linkClasses =
  "inline-flex h-9 min-w-9 items-center justify-center rounded-md border border-border px-3 text-xs font-medium transition-colors hover:border-border-strong hover:bg-surface-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/60 aria-[current=page]:border-accent aria-[current=page]:bg-accent aria-[current=page]:text-accent-foreground";

export function Pagination({
  page,
  totalPages,
  buildHref,
  locale = DEFAULT_LOCALE,
}: PaginationProps) {
  if (totalPages <= 1) {
    return null;
  }

  const t = getT(locale);
  const items = pageItems(totalPages, page);

  return (
    <nav
      aria-label={t("pagination.nav")}
      className="flex flex-col items-center gap-3 border-t border-border pt-6"
    >
      <div className="flex flex-wrap items-center justify-center gap-2">
        {page > 1 ? (
          <Link href={buildHref(page - 1)} className={linkClasses}>
            {t("pagination.previous")}
          </Link>
        ) : (
          <span className="... text-meta text-faint" aria-disabled="true">
            {t("pagination.previous")}
          </span>
        )}

        {items.map((item, index) =>
          item === "ellipsis" ? (
            <span
              key={`ellipsis-${index}`}
              className="px-2 text-meta text-faint"
              aria-hidden="true"
            >
              …
            </span>
          ) : item === page ? (
            <span
              key={item}
              aria-current="page"
              className={cx(linkClasses, "border-accent bg-accent text-accent-foreground")}
            >
              {item}
            </span>
          ) : (
            <Link key={item} href={buildHref(item)} className={linkClasses}>
              {item}
            </Link>
          ),
        )}

        {page < totalPages ? (
          <Link href={buildHref(page + 1)} className={linkClasses}>
            {t("pagination.next")}
          </Link>
        ) : (
          <span className="text-meta text-faint" aria-disabled="true">
            {t("pagination.next")}
          </span>
        )}
      </div>
      <p className="text-meta text-muted">
        {t("pagination.page", { page, totalPages })}
      </p>
    </nav>
  );
}