"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { AuthCard } from "./auth-card";
import { AuthError, AuthSuccess } from "./auth-notice";
import { AuthInput } from "./auth-input";
import { Button } from "../ui/button";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";
import { getT } from "../../lib/i18n/dictionaries";

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

type ForgotPasswordFormProps = {
  locale: Locale;
};

export function ForgotPasswordForm({ locale }: ForgotPasswordFormProps) {
  const t = getT(locale);
  const [email, setEmail] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [sent, setSent] = useState(false);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);

    if (!EMAIL_PATTERN.test(email.trim())) {
      setError(t("auth.emailInvalid"));
      return;
    }

    setLoading(true);
    try {
      const response = await fetch("/api/auth/password/forgot", {
        method: "POST",
        cache: "no-store",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: email.trim() }),
      });

      if (!response.ok) {
        setError(
          response.status === 429
            ? t("auth.rateLimited")
            : response.status === 503
              ? t("auth.emailUnavailable")
              : t("auth.genericError"),
        );
        return;
      }
      setSent(true);
    } catch {
      setError(t("auth.networkError"));
    } finally {
      setLoading(false);
    }
  }

  if (sent) {
    return (
      <AuthCard
        locale={locale}
        eyebrow={t("auth.eyebrow")}
        title={t("auth.checkEmail")}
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
        <AuthSuccess>{t("auth.checkEmailText")}</AuthSuccess>
      </AuthCard>
    );
  }

  return (
    <AuthCard
      locale={locale}
      eyebrow={t("auth.eyebrow")}
      title={t("auth.forgotTitle")}
      description={t("auth.forgotDescription")}
      footer={
        <Link
          href={localizedPath("/login", locale)}
          className="font-medium text-foreground underline-offset-4 hover:underline"
        >
          {t("auth.backToLogin")}
        </Link>
      }
    >
      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        <AuthInput
          id="forgot-email"
          name="email"
          label={t("auth.email")}
          type="email"
          autoComplete="email"
          autoCapitalize="none"
          spellCheck={false}
          required
          value={email}
          onChange={(event) => setEmail(event.target.value)}
        />
        {error ? <AuthError>{error}</AuthError> : null}
        <Button
          type="submit"
          variant="primary"
          size="lg"
          className="w-full"
          disabled={loading}
          aria-busy={loading}
        >
          {loading ? t("auth.verifying") : t("auth.forgotSubmit")}
        </Button>
      </form>
    </AuthCard>
  );
}