import Link from "next/link";
import { Icon } from "../ui/icon";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";
import { requireSession } from "../../lib/workspace-auth";
import { ChangePasswordForm } from "./change-password-form";

type AccountSecurityPageProps = {
  locale: Locale;
};

export async function AccountSecurityPage({
  locale,
}: AccountSecurityPageProps) {
  const t = getT(locale);
  await requireSession(locale, "/account/security");

  return (
    <div className="mx-auto w-full max-w-2xl px-4 py-10 sm:px-6 lg:px-8">
      <Link
        href={localizedPath("/account", locale)}
        className="inline-flex items-center gap-2 text-sm text-muted transition-colors hover:text-foreground"
      >
        <Icon name="arrow-left" className="h-4 w-4" aria-hidden="true" />
        {t("account.securityBack")}
      </Link>

      <h1 className="text-h1 mt-6">{t("account.securityTitle")}</h1>
      <p className="mt-2 text-sm text-muted">{t("account.securityDescription")}</p>

      <div className="mt-6">
        <ChangePasswordForm locale={locale} />
      </div>

      <p className="mt-4 text-xs text-muted">{t("account.securityNote")}</p>
    </div>
  );
}