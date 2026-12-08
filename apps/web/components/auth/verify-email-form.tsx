"use client";

import Link from "next/link";
import { useState } from "react";
import { AuthCard } from "./auth-card";
import { AuthError, AuthSuccess } from "./auth-notice";
import { Button } from "../ui/button";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";
import { getT } from "../../lib/i18n/dictionaries";

type VerifyEmailFormProps = {
  locale: Locale;
  token: string;
};

export function VerifyEmailForm({ locale, token }: VerifyEmailFormProps) {
  const t = getT(locale);
  const [status, setStatus] = useState<"idle" | "verifying" | "success">("idle");
  const [error, setError] = useState<string | null>(null);

  async function handleVerify() {
    setStatus("verifying");
    setError(null);
    try {
      const response = await fetch("/api/auth/email/verify", {
        method: "POST",
        cache: "no-store",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token }),
      });

      if (!response.ok) {
        setError(
          response.status === 429
            ? t("auth.rateLimited")
            : t("auth.invalidToken"),
        );
        setStatus("idle");
        return;
      }
      setStatus("success");
    } catch {
      setError(t("auth.networkError"));
      setStatus("idle");
    }
  }

  if (status === "success") {
    return (
      <AuthCard
        locale={locale}
        eyebrow={t("auth.eyebrow")}
        title={t("auth.verified")}
        description={t("auth.verifiedText")}
        footer={
          <Link
            href={localizedPath("/login", locale)}
            className="font-medium text-foreground underline-offset-4 hover:underline"
          >
            {t("auth.backToLogin")}
          </Link>
        }
      >
        <AuthSuccess>{t("auth.verifiedText")}</AuthSuccess>
      </AuthCard>
    );
  }

  return (
    <AuthCard
      locale={locale}
      eyebrow={t("auth.eyebrow")}
      title={t("auth.verifySubmit")}
      description={t("auth.checkEmailText")}
      footer={
        <Link
          href={localizedPath("/login", locale)}
          className="font-medium text-foreground underline-offset-4 hover:underline"
        >
          {t("auth.backToLogin")}
        </Link>
      }
    >
      <div className="space-y-4">
        {error ? <AuthError>{error}</AuthError> : null}
        <Button
          type="button"
          variant="primary"
          size="lg"
          className="w-full"
          onClick={handleVerify}
          disabled={status === "verifying"}
          aria-busy={status === "verifying"}
        >
          {status === "verifying" ? t("auth.verifying") : t("auth.verifySubmit")}
        </Button>
      </div>
    </AuthCard>
  );
}