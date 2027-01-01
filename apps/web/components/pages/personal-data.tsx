"use client";

import { useState } from "react";
import { clientApiRequest } from "../../lib/client-api";
import type { Locale } from "../../lib/i18n/types";

export function PersonalData({ locale }: { locale: Locale }) {
  const cs = locale === "cs";
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");

  async function run(form: HTMLFormElement, action: string) {
    const clear = action === "clear";
    const zip = action === "archive";
    if (
      busy ||
      (clear &&
        !window.confirm(
          cs
            ? "Zrušit všechna sledování, vypnout oznámení a smazat jejich historii? Účet i obsah zůstanou."
            : "Unfollow everyone, disable notifications and erase their history? Your account and content will remain.",
        ))
    )
      return;
    const password = new FormData(form).get("password");
    form.reset();
    setBusy(true);
    setMessage("");
    try {
      const result = await clientApiRequest(
        "/api/privacy/" +
          (clear ? "clear-activity" : zip ? "archive" : "export"),
        { method: "POST", binary: zip, body: { password } },
      );
      if (!clear) {
        const link = document.createElement("a");
        link.href = URL.createObjectURL(
          zip
            ? (result as Blob)
            : new Blob([JSON.stringify(result, null, 2)], {
                type: "application/json",
              }),
        );
        link.download = zip ? "formnexa.zip" : "formnexa-account.json";
        link.click();
        setTimeout(() => URL.revokeObjectURL(link.href), 30000);
      }
      setMessage(
        clear
          ? cs
            ? "Sledování a oznámení smazána."
            : "Following and notifications cleared."
          : cs
            ? "Export připraven."
            : "Export ready.",
      );
    } catch {
      setMessage(
        cs
          ? "Akce se nezdařila. Ověřte heslo nebo to zkuste později."
          : "Action failed. Check your password or try later.",
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <details className="rounded-2xl border border-border bg-surface p-6">
      <summary className="cursor-pointer font-medium">
        {cs ? "Osobní údaje" : "Personal data"}
      </summary>
      <p className="my-3 text-sm text-muted">
        {cs
          ? "JSON obsahuje e-mail, profil, sledování, nastavení oznámení, sbírky, vlastní komentáře a přehled projektů a modelů bez souborů. Uložte ho v soukromí."
          : "JSON includes email, profile, follows, notification settings, collections, your comments and a project and model overview without files. Store it privately."}
      </p>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          const button = (event.nativeEvent as SubmitEvent).submitter;
          void run(
            event.currentTarget,
            button?.getAttribute("value") || "export",
          );
        }}
      >
        <fieldset disabled={busy} className="grid min-w-0 gap-3 text-sm">
          <label>
            {cs ? "Aktuální heslo k účtu" : "Current account password"}
            <input
              required
              name="password"
              type="password"
              autoComplete="current-password"
              className="mt-2 block w-full rounded-md border border-border bg-surface p-3"
            />
          </label>
          <button className="rounded-md border border-border p-3 text-accent-strong">
            {cs ? "Stáhnout JSON" : "Download JSON"}
          </button>
          <button
            value="archive"
            className="rounded-md border border-border p-3 text-accent-strong"
          >
            {cs ? "Stáhnout ZIP se soubory" : "Download ZIP with files"}
          </button>
          <p className="text-xs text-muted">
            {cs
              ? "ZIP obsahuje i ověřené soukromé a archivované soubory. Vynechané položky najdete v account.json."
              : "Includes verified private and archived files. See account.json for exclusions."}
          </p>
          <button value="clear" className="p-2 underline">
            {cs
              ? "Smazat sledování a oznámení"
              : "Clear following and notifications"}
          </button>
        </fieldset>
        <p role="status" className="mt-2 text-sm">
          {message}
        </p>
      </form>
    </details>
  );
}
