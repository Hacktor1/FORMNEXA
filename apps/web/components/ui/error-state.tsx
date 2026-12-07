import { ButtonLink } from "./button-link";
import { Icon } from "./icon";
import { cx } from "../../lib/cx";

export type ErrorStateProps = {
  title: string;
  description: string;
  actionLabel?: string;
  actionHref?: string | null;
  className?: string;
};

export function ErrorState({
  title,
  description,
  actionLabel = "Zkusit znovu",
  actionHref = "/explore",
  className,
}: ErrorStateProps) {
  return (
    <div
      role="alert"
      className={cx(
        "rounded-xl border border-danger/30 bg-danger/10 p-6 text-center sm:p-8",
        className,
      )}
    >
      <div className="mx-auto grid h-11 w-11 place-items-center rounded-lg border border-danger/30 bg-danger/10 text-danger">
        <Icon name="alert" className="h-5 w-5" />
      </div>
      <h2 className="text-h3 mt-4">{title}</h2>
      <p className="text-small mx-auto mt-1 max-w-md">{description}</p>
      {actionHref ? (
        <div className="mt-4">
          <ButtonLink href={actionHref} variant="secondary" size="sm">
            {actionLabel}
          </ButtonLink>
        </div>
      ) : null}
    </div>
  );
}