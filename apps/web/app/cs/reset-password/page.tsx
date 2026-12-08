import type { Metadata } from "next";
import Link from "next/link";
import { AuthCard } from "../../../components/auth/auth-card";
import { AuthError } from "../../../components/auth/auth-notice";
import { ResetPasswordForm } from "../../../components/auth/reset-password-form";
import { localizedPath } from "../../../lib/i18n/routing";
import { getT } from "../../../lib/i18n/dictionaries";

export const metadata: Metadata = {
  title: "Obnovení hesla — FORMNEXA",
  description: "Zvolte nové heslo pro svůj účet FORMNEXA.",
};

type PageProps = {
  searchParams: Promise<{ token?: string | string[] }>;
};

function firstParam(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

export default async function ResetPasswordPage({ searchParams }: PageProps) {
  const token = firstParam((await searchParams).token);
  const locale = "cs" as const;
  const t = getT(locale);

  if (!token) {
    return (
      <AuthCard
        locale={locale}
        eyebrow={t("auth.eyebrow")}
        title={t("auth.resetTitle")}
        description={t("auth.invalidToken")}
        footer={
          <Link
            href={localizedPath("/forgot-password", locale)}
            className="font-medium text-foreground underline-offset-4 hover:underline"
          >
            {t("auth.forgotLink")}
          </Link>
        }
      >
        <AuthError>{t("auth.invalidToken")}</AuthError>
      </AuthCard>
    );
  }

  return <ResetPasswordForm locale={locale} token={token} />;
}