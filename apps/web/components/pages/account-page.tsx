import { ReportHistory } from "./report-history";
import { PersonalData } from "./personal-data";
import { redirect } from "next/navigation";
import { Badge } from "../ui/badge";
import { ButtonLink } from "../ui/button-link";
import { Icon } from "../ui/icon";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import { formatDate } from "../../lib/i18n/format";
import type { Locale } from "../../lib/i18n/types";
import { requireSession } from "../../lib/workspace-auth";
import { getInitials } from "../../lib/initials";
import { ResendVerificationButton } from "./resend-verification-button";
import { SignOutButton } from "./sign-out-button";

type AccountPageProps = {
  locale: Locale;
};

function Field({
  label,
  value,
  hint,
}: {
  label: string;
  value: string;
  hint?: string;
}) {
  return (
    <div className="rounded-lg border border-border bg-surface-2 p-3">
      <dt className="text-xs text-muted">{label}</dt>
      <dd className="mt-1 [overflow-wrap:anywhere] text-sm font-medium text-foreground">
        {value}
      </dd>
      {hint ? <p className="mt-1 text-xs text-faint">{hint}</p> : null}
    </div>
  );
}

export async function AccountPage({ locale }: AccountPageProps) {
  const t = getT(locale);
  const session = await requireSession(locale, "/account");
  const user = session.user;

  if (!user) {
    redirect(localizedPath("/login", locale));
  }

  const verified = user.email_verified;
  const initials = getInitials(user.display_name);

  return (
    <div className="mx-auto w-full max-w-4xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-h1">{t("account.title")}</h1>
          <p className="mt-2 text-sm text-muted">{t("account.subtitle")}</p>
        </div>
        <ButtonLink href={localizedPath("/workspace", locale)} variant="secondary">
          <Icon name="grid" className="h-4 w-4" aria-hidden="true" />
          {t("account.backToWorkspace")}
        </ButtonLink>
      </div>

      <div className="mt-8 grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]">
        <section
          aria-labelledby="account-profile"
          className="rounded-2xl border border-border bg-surface p-6 shadow-sm sm:p-8"
        >
          <h2 id="account-profile" className="text-h3">
            {t("account.profile")}
          </h2>

          <div className="mt-5 flex flex-wrap items-center gap-4">
            <div
              className="grid h-14 w-14 place-items-center rounded-2xl bg-accent/15 text-lg font-semibold text-accent-strong"
              aria-hidden="true"
            >
              {initials}
            </div>
            <div className="min-w-0 max-w-full">
              <p className="truncate text-lg font-semibold text-foreground">
                {user.display_name}
              </p>
              <p className="truncate text-sm text-muted">{user.email}</p>
              <div className="mt-2 flex flex-wrap gap-2">
                <Badge tone={verified ? "success" : "warning"}>
                  {verified
                    ? t("account.emailVerified")
                    : t("account.emailUnverified")}
                </Badge>
                <Badge tone={user.is_active ? "neutral" : "danger"}>
                  {user.is_active ? t("account.active") : t("account.inactive")}
                </Badge>
              </div>
            </div>
          </div>

          <dl className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <Field
                label={t("account.displayName")}
                value={user.display_name}
                hint={`${t("account.readonly")} — ${t("account.readonlyHint")}`}
              />
            </div>
            <Field
              label={t("account.email")}
              value={user.email}
              hint={t("account.emailChangeHint")}
            />
            <Field
              label={t("account.memberSince")}
              value={formatDate(user.created_at, locale)}
            />
            <Field
              label={t("account.accountStatus")}
              value={user.is_active ? t("account.active") : t("account.inactive")}
              hint={t("account.accountInfoDescription")}
            />
          </dl>

          {!verified ? (
            <div className="mt-5 rounded-lg border border-warning/20 bg-warning/10 p-4">
              <p className="text-sm font-medium text-warning">
                {t("account.emailUnverifiedHint")}
              </p>
              <div className="mt-3">
                <ResendVerificationButton email={user.email} locale={locale} />
              </div>
            </div>
          ) : null}

          {!user.is_active ? (
            <p role="alert" className="mt-4 text-sm text-danger">
              {t("account.inactiveWarning")}
            </p>
          ) : null}
        </section>

        <aside className="space-y-6">
          <section
            aria-labelledby="account-security"
            className="rounded-2xl border border-border bg-surface p-6 shadow-sm"
          >
            <h2 id="account-security" className="text-h3">
              {t("account.security")}
            </h2>
            <p className="mt-2 text-sm text-muted">
              {t("account.securityDescription")}
            </p>
            <ButtonLink
              href={localizedPath("/account/security", locale)}
              variant="primary"
              className="mt-4 w-full"
            >
              <Icon name="key" className="h-4 w-4" aria-hidden="true" />
              {t("account.changePassword")}
            </ButtonLink>
            <p className="mt-3 text-xs text-muted">{t("account.securityNote")}</p>
          </section>

          <section
            aria-labelledby="account-account-info"
            className="rounded-2xl border border-border bg-surface p-6 shadow-sm"
          >
            <h2 id="account-account-info" className="text-h3">
              {t("account.accountInfo")}
            </h2>
            <p className="mt-2 text-sm text-muted">
              {t("account.accountInfoDescription")}
            </p>
            <div className="mt-4">
              <SignOutButton locale={locale} />
            </div>
          </section>
          <ReportHistory locale={locale} />
          <PersonalData locale={locale} />
        </aside>
      </div>
    </div>
  );
}