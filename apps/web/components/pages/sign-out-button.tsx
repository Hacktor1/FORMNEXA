"use client";

import { useState } from "react";
import { Button } from "../ui/button";
import { Icon } from "../ui/icon";
import { clientLogout } from "../../lib/client-api";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";

type SignOutButtonProps = {
  locale: Locale;
};

export function SignOutButton({ locale }: SignOutButtonProps) {
  const t = getT(locale);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSignOut() {
    setSaving(true);
    setError(null);

    try {
      await clientLogout();
      window.location.assign(localizedPath("/", locale));
    } catch (caught) {
      setSaving(false);
      if ((caught as { status?: number }).status === 401) {
        window.location.assign(localizedPath("/", locale));
        return;
      }
      setError(t("account.logoutError"));
    }
  }

  return (
    <div>
      <Button
        type="button"
        variant="secondary"
        onClick={handleSignOut}
        disabled={saving}
      >
        <Icon name="logout" className="h-4 w-4" aria-hidden="true" />
        {saving ? t("account.loading") : t("account.signOut")}
      </Button>
      <p className="mt-2 text-xs text-muted">{t("account.signOutDescription")}</p>
      {error ? (
        <p role="alert" className="mt-2 text-xs text-danger">
          {error}
        </p>
      ) : null}
    </div>
  );
}