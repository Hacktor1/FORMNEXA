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

type ResetPasswordFormProps = {
  locale: Locale;
  token: string;
};

export function ResetPasswordForm({ locale, token }: ResetPasswordFormProps) {
  const t = getT(locale);
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [errors, setErrors] = useState<{
    password?: string;
    confirmPassword?: string;
  }>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrors({});
    setFormError(null);

    const nextErrors: { password?: string; confirmPassword?: string } = {};
    if (password.length < 12) {
      nextErrors.password = t("auth.passwordTooShort");
    }
    if (password !== confirmPassword) {
      nextErrors.confirmPassword = t("auth.passwordMismatch");
    }
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      return;
    }

    setLoading(true);
    try {
      const response = await fetch("/api/auth/password/reset", {
        method: "POST",
        cache: "no-store",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token, new_password: password }),
      });

      if (!response.ok) {
        setFormError(
          response.status === 429
            ? t("auth.rateLimited")
            : t("auth.invalidToken"),
        );
        return;
      }

      window.history.replaceState(null, "", window.location.pathname);
      setSuccess(true);
    } catch {
      setFormError(t("auth.networkError"));
    } finally {
      setLoading(false);
    }
  }

  if (success) {
    return (
      <AuthCard
        locale={locale}
        eyebrow={t("auth.eyebrow")}
        title={t("auth.resetSuccess")}
        description={t("auth.resetSuccessText")}
        footer={
          <Link
            href={localizedPath("/login", locale)}
            className="font-medium text-foreground underline-offset-4 hover:underline"
          >
            {t("auth.backToLogin")}
          </Link>
        }
      >
        <AuthSuccess>{t("auth.resetSuccessText")}</AuthSuccess>
      </AuthCard>
    );
  }

  return (
    <AuthCard
      locale={locale}
      eyebrow={t("auth.eyebrow")}
      title={t("auth.resetTitle")}
      description={t("auth.resetDescription")}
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
          id="reset-password"
          name="new_password"
          label={t("auth.password")}
          type="password"
          autoComplete="new-password"
          required
          minLength={12}
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          error={errors.password}
        />
        <AuthInput
          id="reset-confirm-password"
          name="confirm_password"
          label={t("auth.passwordConfirm")}
          type="password"
          autoComplete="new-password"
          required
          minLength={12}
          value={confirmPassword}
          onChange={(event) => setConfirmPassword(event.target.value)}
          error={errors.confirmPassword}
        />

        {formError ? <AuthError>{formError}</AuthError> : null}

        <Button
          type="submit"
          variant="primary"
          size="lg"
          className="w-full"
          disabled={loading}
          aria-busy={loading}
        >
          {loading ? t("auth.verifying") : t("auth.resetSubmit")}
        </Button>
      </form>
    </AuthCard>
  );
}