import Link from "next/link";
import type { ReactNode } from "react";
import { cx } from "../../lib/cx";

export type CategoryPillProps = {
  label: string;
  href: string;
  active?: boolean;
  children?: ReactNode;
};

export function CategoryPill({
  label,
  href,
  active = false,
  children,
}: CategoryPillProps) {
  return (
    <Link
      href={href}
      aria-current={active ? "page" : undefined}
      className={cx(
        "inline-flex h-9 shrink-0 items-center rounded-full border px-3.5 text-sm transition-colors",
        active
          ? "border-accent/40 bg-accent/10 text-accent-strong"
          : "border-border bg-surface text-muted hover:border-border-strong hover:bg-surface-2 hover:text-foreground",
      )}
    >
      {children ?? label}
    </Link>
  );
}