"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { GoogleSignIn } from "./google-sign-in";
import { AuthCard } from "./auth-card";
import { AuthError, AuthSuccess } from "./auth-notice";
import { AuthInput } from "./auth-input";
import { Button } from "../ui/button";
import { safeNextPath } from "../../lib/auth-redirect";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";
import { getT } from "../../lib/i18n/dictionaries";

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

type RegisterFormProps = {
  locale: Locale;
  next?: string;
};

export function RegisterForm({ locale, next }: RegisterFormProps) {
  const t = getT(locale);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const [loading, setLoading] = useState(false);

  const destination = safeNextPath(next, "/");
  const loginHref = `${localizedPath("/login", locale)}${
    destination === "/" ? "" : `?next=${encodeURIComponent(destination)}`
  }`;

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrors({});
    setFormError(null);

    const nextErrors: Record<string, string> = {};
    if (!name.trim()) {
      nextErrors.name = t("auth.required");
    } else if (name.trim().length > 120) {
      nextErrors.name = t("auth.required");
    }
    if (!email.trim()) {
      nextErrors.email = t("auth.required");
    } else if (!EMAIL_PATTERN.test(email.trim())) {
      nextErrors.email = t("auth.emailInvalid");
    }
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
      const response = await fetch("/api/auth/register", {
        method: "POST",
        cache: "no-store",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: name.trim(),
          email: email.trim(),
          password,
        }),
      });

      if (!response.ok) {
        setFormError(
          response.status === 429
            ? t("auth.rateLimited")
            : t("auth.registerError"),
        );
        return;
      }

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
        title={t("auth.registerSuccessTitle")}
        description={t("auth.registerSuccessText")}
        footer={
          <Link
            href={loginHref}
            className="font-medium text-foreground underline-offset-4 hover:underline"
          >
            {t("auth.loginLink")}
          </Link>
        }
      >
        <AuthSuccess>
          {t("auth.checkEmail")}. {t("auth.checkEmailText")}
        </AuthSuccess>
      </AuthCard>
    );
  }

  return (
    <AuthCard
      locale={locale}
      eyebrow={t("auth.eyebrow")}
      title={t("auth.registerTitle")}
      description={t("auth.registerDescription")}
      footer={
        <>
          {t("auth.haveAccount")}{" "}
          <Link
            href={localizedPath("/login", locale)}
            className="font-medium text-foreground underline-offset-4 hover:underline"
          >
            {t("auth.loginLink")}
          </Link>
        </>
      }
    >
      <GoogleSignIn locale={locale} destination={destination} />
      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        <AuthInput
          id="register-name"
          name="name"
          label={t("auth.name")}
          type="text"
          autoComplete="name"
          required
          maxLength={120}
          value={name}
          onChange={(event) => setName(event.target.value)}
          error={errors.name}
        />
        <AuthInput
          id="register-email"
          name="email"
          label={t("auth.email")}
          type="email"
          autoComplete="email"
          autoCapitalize="none"
          spellCheck={false}
          required
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          error={errors.email}
        />
        <AuthInput
          id="register-password"
          name="password"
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
          id="register-confirm-password"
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
          {loading ? t("auth.verifying") : t("auth.registerSubmit")}
        </Button>
      </form>
    </AuthCard>
  );
}