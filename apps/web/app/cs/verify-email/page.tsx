import type { Metadata } from "next";
import Link from "next/link";
import { AuthCard } from "../../../components/auth/auth-card";
import { AuthError } from "../../../components/auth/auth-notice";
import { VerifyEmailForm } from "../../../components/auth/verify-email-form";
import { localizedPath } from "../../../lib/i18n/routing";
import { getT } from "../../../lib/i18n/dictionaries";

export const metadata: Metadata = {
  title: "Ověření e-mailu — FORMNEXA",
  description: "Ověřte svou e-mailovou adresu FORMNEXA.",
};

type PageProps = {
  searchParams: Promise<{ token?: string | string[] }>;
};

function firstParam(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

export default async function VerifyEmailPage({ searchParams }: PageProps) {
  const token = firstParam((await searchParams).token);
  const locale = "cs" as const;
  const t = getT(locale);

  if (!token) {
    return (
      <AuthCard
        locale={locale}
        eyebrow={t("auth.eyebrow")}
        title={t("auth.verifySubmit")}
        description={t("auth.invalidToken")}
        footer={
          <Link
            href={localizedPath("/login", locale)}
            className="font-medium text-foreground underline-offset-4 hover:underline"
          >
            {t("auth.backToLogin")}
          </Link>
        }
      >
        <AuthError>{t("auth.missingToken")}</AuthError>
      </AuthCard>
    );
  }

  return <VerifyEmailForm locale={locale} token={token} />;
}