import { ButtonLink } from "./button-link";
import { Icon } from "./icon";
import { cx } from "../../lib/cx";
import { localizedPath } from "../../lib/i18n/routing";
import { getT } from "../../lib/i18n/dictionaries";
import { DEFAULT_LOCALE, type Locale } from "../../lib/i18n/types";

export type ErrorStateProps = {
  title: string;
  description: string;
  actionLabel?: string;
  actionHref?: string | null;
  locale?: Locale;
  className?: string;
};

export function ErrorState({
  title,
  description,
  actionLabel,
  actionHref,
  locale = DEFAULT_LOCALE,
  className,
}: ErrorStateProps) {
  const t = getT(locale);
  const resolvedActionLabel = actionLabel ?? t("model.retry");
  const resolvedActionHref = actionHref ?? localizedPath("/explore", locale);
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
      {resolvedActionHref ? (
        <div className="mt-4">
          <ButtonLink href={resolvedActionHref} variant="secondary" size="sm">
            {resolvedActionLabel}
          </ButtonLink>
        </div>
      ) : null}
    </div>
  );
}