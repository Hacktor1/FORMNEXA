import { ButtonLink } from "../ui/button-link";
import { EmptyState } from "../ui/empty-state";
import { Icon } from "../ui/icon";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import { DEFAULT_LOCALE, type Locale } from "../../lib/i18n/types";

export type ModelNotFoundProps = {
  locale?: Locale;
};

export default function ModelNotFound({
  locale = DEFAULT_LOCALE,
}: ModelNotFoundProps) {
  const t = getT(locale);

  return (
    <main className="mx-auto w-full max-w-3xl px-4 py-20 sm:px-6 lg:px-8">
      <EmptyState
        title={t("model.notFoundTitle")}
        description={t("model.notFoundDescription")}
        action={
          <ButtonLink
            href={localizedPath("/explore", locale)}
            variant="primary"
            size="sm"
          >
            {t("model.notFoundAction")}
          </ButtonLink>
        }
        icon={<Icon name="cube" className="h-5 w-5" />}
      />
    </main>
  );
}