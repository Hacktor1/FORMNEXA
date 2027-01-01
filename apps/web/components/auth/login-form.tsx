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

type LoginFormProps = {
  locale: Locale;
  next?: string;
};

export function LoginForm({ locale, next }: LoginFormProps) {
  const t = getT(locale);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [errors, setErrors] = useState<{ email?: string; password?: string }>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [verificationRequired, setVerificationRequired] = useState(false);
  const [verificationSent, setVerificationSent] = useState(false);
  const [resending, setResending] = useState(false);
  const [loading, setLoading] = useState(false);

  const destination = safeNextPath(
    next,
    locale === "cs" ? "/cs/explore" : "/explore",
  );

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrors({});
    setFormError(null);
    setVerificationRequired(false);
    setVerificationSent(false);

    const nextErrors: { email?: string; password?: string } = {};
    if (!email.trim()) {
      nextErrors.email = t("auth.required");
    } else if (!EMAIL_PATTERN.test(email.trim())) {
      nextErrors.email = t("auth.emailInvalid");
    }
    if (!password) {
      nextErrors.password = t("auth.required");
    }
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      return;
    }

    setLoading(true);
    try {
      const response = await fetch("/api/auth/login", {
        method: "POST",
        cache: "no-store",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email: email.trim(),
          password,
        }),
      });

      if (!response.ok) {
        if (response.status === 403) {
          setVerificationRequired(true);
          setPassword("");
          setFormError(t("auth.verificationRequired"));
          return;
        }
        setFormError(
          response.status === 429
            ? t("auth.rateLimited")
            : response.status === 401 || response.status === 400
              ? t("auth.loginError")
              : t("auth.genericError"),
        );
        return;
      }

      window.location.assign(destination);
    } catch {
      setFormError(t("auth.networkError"));
    } finally {
      setLoading(false);
    }
  }

  async function resendVerification() {
    setResending(true);
    setVerificationSent(false);
    setFormError(null);
    try {
      const response = await fetch("/api/auth/email/resend", {
        method: "POST",
        cache: "no-store",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: email.trim() }),
      });
      if (response.ok) {
        setVerificationSent(true);
      } else if (response.status === 429) {
        setFormError(t("auth.rateLimited"));
      } else {
        setFormError(t("auth.emailUnavailable"));
      }
    } catch {
      setFormError(t("auth.networkError"));
    } finally {
      setResending(false);
    }
  }

  return (
    <AuthCard
      locale={locale}
      eyebrow={t("auth.eyebrow")}
      title={t("auth.loginTitle")}
      description={t("auth.loginDescription")}
      footer={
        <>
          {t("auth.noAccount")}{" "}
          <Link
            href={localizedPath("/register", locale)}
            className="font-medium text-foreground underline-offset-4 hover:underline"
          >
            {t("auth.registerLink")}
          </Link>
          <span className="mx-2 text-faint">·</span>
          <Link
            href={localizedPath("/forgot-password", locale)}
            className="font-medium text-foreground underline-offset-4 hover:underline"
          >
            {t("auth.forgotLink")}
          </Link>
        </>
      }
    >
      <GoogleSignIn locale={locale} destination={destination} />
      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        <div>
          <AuthInput
            id="login-email"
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
        </div>
        <div>
          <AuthInput
            id="login-password"
            name="password"
            label={t("auth.password")}
            type="password"
            autoComplete="current-password"
            required
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            error={errors.password}
          />
        </div>

        {verificationRequired ? (
          <div className="space-y-3">
            <AuthError>{t("auth.verificationRequired")}</AuthError>
            <Button
              type="button"
              variant="secondary"
              size="sm"
              className="w-full"
              onClick={resendVerification}
              disabled={resending}
              aria-busy={resending}
            >
              {resending
                ? t("auth.verificationSending")
                : t("auth.verificationResend")}
            </Button>
            {verificationSent ? (
              <AuthSuccess>{t("auth.verificationSent")}</AuthSuccess>
            ) : null}
          </div>
        ) : formError ? (
          <AuthError>{formError}</AuthError>
        ) : null}

        <Button
          type="submit"
          variant="primary"
          size="lg"
          className="w-full"
          disabled={loading}
          aria-busy={loading}
        >
          {loading ? t("auth.verifying") : t("auth.loginSubmit")}
        </Button>

        <p className="text-center text-xs text-faint">{t("auth.sessionHint")}</p>
      </form>
    </AuthCard>
  );
}