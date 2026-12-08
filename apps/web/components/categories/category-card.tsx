import Link from "next/link";
import { modelCountLabel } from "../../lib/count";
import { categoryLabel, type Category } from "../../lib/categories";
import { buildExploreHref } from "../../lib/explore-href";
import { cx } from "../../lib/cx";
import { getT } from "../../lib/i18n/dictionaries";
import { DEFAULT_LOCALE, type Locale } from "../../lib/i18n/types";

export type CategoryCardProps = {
  category: Category;
  count?: number;
  locale?: Locale;
  className?: string;
};

export function CategoryCard({
  category,
  count,
  locale = DEFAULT_LOCALE,
  className,
}: CategoryCardProps) {
  const t = getT(locale);
  const label = categoryLabel(category.slug, locale);

  return (
    <Link
      href={buildExploreHref({ category: category.slug, locale })}
      className={cx(
        "group flex items-center gap-3 rounded-xl border border-border bg-surface p-4 transition-colors hover:border-border-strong hover:bg-surface-2/60",
        className,
      )}
    >
      <span className="grid h-10 w-10 shrink-0 place-items-center rounded-lg border border-border bg-surface-2 text-sm font-semibold text-muted transition-colors group-hover:border-accent/40 group-hover:bg-accent/10 group-hover:text-accent-strong">
        {label.charAt(0).toUpperCase()}
      </span>
      <span className="min-w-0 flex-1">
        <span className="block truncate text-sm font-medium text-foreground">
          {label}
        </span>
        <span className="text-meta mt-0.5 block">
          {count === undefined
            ? t("modelCard.category")
            : modelCountLabel(count, undefined, locale)}
        </span>
      </span>
      <span
        aria-hidden="true"
        className="h-4 w-4 shrink-0 text-faint transition-transform group-hover:translate-x-0.5 group-hover:text-accent"
      >
        →
      </span>
    </Link>
  );
}