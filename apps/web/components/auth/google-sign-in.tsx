"use client";

import Script from "next/script";
import { useEffect, useRef, useState } from "react";
import { getT } from "../../lib/i18n/dictionaries";
import type { Locale } from "../../lib/i18n/types";

type Config = { client_id: string; nonce: string };
type Identity = {
  initialize: (config: Config & {
    callback: (response: { credential: string }) => void;
    auto_select: boolean;
  }) => void;
  renderButton: (root: HTMLElement, options: Record<string, string | number>) => void;
};

export function GoogleSignIn({ locale, destination }: { locale: Locale; destination: string }) {
  const t = getT(locale);
  const root = useRef<HTMLDivElement>(null);
  const [config, setConfig] = useState<Config | null>(null);
  const [ready, setReady] = useState(false);
  const [status, setStatus] = useState<"busy" | "failed" | "existing" | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (location.protocol !== "https:" && location.hostname !== "localhost") return;
    const controller = new AbortController();
    fetch("/api/auth/google/challenge", {
      method: "POST", cache: "no-store", signal: controller.signal,
    }).then(async (response) => {
      if (!response.ok) return;
      const data = await response.json();
      if (!controller.signal.aborted && data.enabled) {
        setConfig({ client_id: data.client_id, nonce: data.nonce });
      }
    }).catch(() => { /* Local email sign-in remains available. */ });
    return () => controller.abort();
  }, [attempt]);

  useEffect(() => {
    const element = root.current;
    if (!config || !ready || !element) return;
    let active = true;
    const id = (window as Window & { google?: { accounts: { id: Identity } } }).google?.accounts.id;
    if (!id) return;
    id.initialize({
      ...config, auto_select: false,
      callback: async ({ credential }) => {
        if (!active) return;
        setStatus("busy");
        try {
          const result = await fetch("/api/auth/google", {
            method: "POST", cache: "no-store",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ credential }),
          });
          if (!active) return;
          if (result.ok) window.location.assign(destination);
          else setStatus(result.status === 409 ? "existing" : "failed");
        } catch {
          if (active) setStatus("failed");
        }
      },
    });
    id.renderButton(element, {
      type: "standard", theme: "outline", size: "large", text: "continue_with",
      locale, width: Math.min(340, element.clientWidth),
    });
    return () => { active = false; element.replaceChildren(); };
  }, [config, ready, destination, locale]);

  if (!config) return null;
  return (
    <div className="mb-5 border-b border-border pb-5">
      <Script src="https://accounts.google.com/gsi/client"
        onReady={() => setReady(true)} onError={() => setStatus("failed")} />
      <div className="flex justify-center" hidden={Boolean(status)} ref={root} />
      {status && <p role="status" className="text-sm text-muted">
        {status === "busy" ? t("auth.googleBusy") : status === "existing" ? t("auth.googleExisting") : t("auth.googleFailed")}
      </p>}
      {status === "failed" && (
        <button type="button" className="mt-2 text-sm text-accent-strong underline"
          onClick={() => {
            if (!ready) { window.location.reload(); return; }
            setConfig(null);
            setStatus(null);
            setAttempt(attempt + 1);
          }}>{t("common.retry")}</button>
      )}
    </div>
  );
}
