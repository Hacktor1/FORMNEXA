"use client";

import { useState } from "react";
import { Button } from "../ui/button";
import { ApiError } from "../../lib/api";
import { clientChangePassword } from "../../lib/client-api";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";

type ChangePasswordFormProps = {
  locale: Locale;
};

export function ChangePasswordForm({ locale }: ChangePasswordFormProps) {
  const t = getT(locale);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function validate(): string | null {
    if (!currentPassword || !newPassword || !confirmPassword) {
      return t("account.required");
    }
    if (newPassword.length < 12) {
      return t("account.passwordTooShort");
    }
    if (newPassword !== confirmPassword) {
      return t("account.passwordMismatch");
    }
    if (newPassword === currentPassword) {
      return t("account.passwordSame");
    }
    return null;
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const validationError = validate();
    if (validationError) {
      setError(validationError);
      return;
    }

    setSaving(true);
    setError(null);

    try {
      await clientChangePassword({
        current_password: currentPassword,
        new_password: newPassword,
      });
      window.location.assign(localizedPath("/account", locale));
    } catch (caught) {
      setSaving(false);
      const status = (caught as { status?: number }).status;
      if (status === 401) {
        setError(t("account.passwordCurrentIncorrect"));
      } else if (status === 400) {
        setError(t("account.passwordSame"));
      } else if (caught instanceof ApiError && caught.status === 422) {
        setError(t("account.changePasswordError"));
      } else {
        setError(t("account.changePasswordError"));
      }
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-2xl border border-border bg-surface p-6 shadow-sm sm:p-8"
    >
      {error ? (
        <div
          role="alert"
          className="mb-5 rounded-lg border border-danger/30 bg-danger/10 px-4 py-3 text-sm text-danger"
        >
          {error}
        </div>
      ) : null}

      <div className="grid gap-5">
        <label className="flex flex-col gap-2">
          <span className="text-sm font-medium">{t("account.currentPassword")}</span>
          <input
            type="password"
            name="current_password"
            value={currentPassword}
            onChange={(event) => setCurrentPassword(event.target.value)}
            autoComplete="current-password"
            required
            maxLength={1024}
            className="h-10 rounded-md border border-border bg-bg px-3 text-sm text-foreground outline-none transition-colors placeholder:text-faint focus:border-accent focus:ring-2 focus:ring-accent/30"
          />
        </label>

        <label className="flex flex-col gap-2">
          <span className="text-sm font-medium">{t("account.newPassword")}</span>
          <input
            type="password"
            name="new_password"
            value={newPassword}
            onChange={(event) => setNewPassword(event.target.value)}
            autoComplete="new-password"
            required
            minLength={12}
            maxLength={1024}
            className="h-10 rounded-md border border-border bg-bg px-3 text-sm text-foreground outline-none transition-colors placeholder:text-faint focus:border-accent focus:ring-2 focus:ring-accent/30"
          />
          <span className="text-xs text-muted">{t("account.passwordHint")}</span>
        </label>

        <label className="flex flex-col gap-2">
          <span className="text-sm font-medium">{t("account.confirmPassword")}</span>
          <input
            type="password"
            name="confirm_password"
            value={confirmPassword}
            onChange={(event) => setConfirmPassword(event.target.value)}
            autoComplete="new-password"
            required
            minLength={12}
            maxLength={1024}
            className="h-10 rounded-md border border-border bg-bg px-3 text-sm text-foreground outline-none transition-colors placeholder:text-faint focus:border-accent focus:ring-2 focus:ring-accent/30"
          />
        </label>
      </div>

      <div className="mt-6 flex flex-wrap items-center gap-3 border-t border-border pt-5">
        <Button type="submit" disabled={saving}>
          {saving ? t("account.changePasswordSaving") : t("account.changePasswordSubmit")}
        </Button>
        <a
          href={localizedPath("/account", locale)}
          className="inline-flex items-center gap-2 rounded-md px-3 py-2 text-sm text-muted transition-colors hover:bg-surface-2 hover:text-foreground"
        >
          {t("account.securityBack")}
        </a>
      </div>
    </form>
  );
}