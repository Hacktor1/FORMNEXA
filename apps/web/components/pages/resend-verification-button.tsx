"use client";

import { useState } from "react";
import { Button } from "../ui/button";
import { ApiError } from "../../lib/api";
import { clientApiRequest } from "../../lib/client-api";
import { getT } from "../../lib/i18n/dictionaries";
import type { Locale } from "../../lib/i18n/types";

type ResendVerificationButtonProps = {
  email: string;
  locale: Locale;
};

type Status = "idle" | "sending" | "sent" | "error";

export function ResendVerificationButton({
  email,
  locale,
}: ResendVerificationButtonProps) {
  const t = getT(locale);
  const [status, setStatus] = useState<Status>("idle");
  const [error, setError] = useState<string | null>(null);

  async function handleResend() {
    setStatus("sending");
    setError(null);

    try {
      await clientApiRequest<{ message: string }>("/api/auth/email/resend", {
        method: "POST",
        body: { email },
      });
      setStatus("sent");
    } catch (caught) {
      setStatus("error");
      setError(
        caught instanceof ApiError && caught.status === 503
          ? t("account.verificationUnavailable")
          : t("account.verificationError"),
      );
    }
  }

  if (status === "sent") {
    return (
      <p role="status" className="mt-4 rounded-lg border border-success/20 bg-success/10 px-3 py-2 text-sm text-success">
        {t("account.verificationSent")}
      </p>
    );
  }

  return (
    <div>
      <Button
        type="button"
        variant="secondary"
        size="sm"
        onClick={handleResend}
        disabled={status === "sending"}
      >
        {status === "sending" ? t("account.resending") : t("account.resendVerification")}
      </Button>
      {error ? (
        <p role="alert" className="mt-2 text-xs text-danger">
          {error}
        </p>
      ) : null}
    </div>
  );
}