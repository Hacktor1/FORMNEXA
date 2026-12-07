import type { ReactNode } from "react";
import { Icon } from "../ui/icon";
import { cx } from "../../lib/cx";

export type EmptyStateProps = {
  title: string;
  description?: string;
  action?: ReactNode;
  icon?: ReactNode;
  className?: string;
};

export function EmptyState({
  title,
  description,
  action,
  icon,
  className,
}: EmptyStateProps) {
  return (
    <div
      className={cx(
        "rounded-xl border border-border bg-surface p-6 text-center sm:p-8",
        className,
      )}
    >
      <div className="mx-auto grid h-11 w-11 place-items-center rounded-lg border border-border bg-surface-2 text-muted">
        {icon ?? <Icon name="search" className="h-5 w-5" />}
      </div>
      <h2 className="text-h3 mt-4">{title}</h2>
      {description ? (
        <p className="text-small mx-auto mt-1 max-w-md">{description}</p>
      ) : null}
      {action ? <div className="mt-4">{action}</div> : null}
    </div>
  );
}