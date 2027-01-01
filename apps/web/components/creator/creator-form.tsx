"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { ApiError, type CreatorProfile } from "../../lib/api";
import {
  clientCreateCreator,
  clientUpdateCreator,
} from "../../lib/client-api";
import { Button } from "../ui/button";
import { Icon } from "../ui/icon";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";

export function CreatorForm({
  locale,
  initial,
}: {
  locale: Locale;
  initial: CreatorProfile | null;
}) {
  const t = getT(locale);
  const router = useRouter();
  const isEdit = Boolean(initial);
  const [displayName, setDisplayName] = useState(initial?.display_name ?? "");
  const [slug, setSlug] = useState(initial?.slug ?? "");
  const [biography, setBiography] = useState(initial?.biography ?? "");
  const [profileImageUrl, setProfileImageUrl] = useState(
    initial?.profile_image_url ?? "",
  );
  const [website, setWebsite] = useState(initial?.website ?? "");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError(null);

    const payload = {
      display_name: displayName.trim(),
      biography: biography.trim() || null,
      profile_image_url: profileImageUrl.trim() || null,
      website: website.trim() || null,
    };

    try {
      if (isEdit) {
        await clientUpdateCreator(payload);
      } else {
        await clientCreateCreator({
          ...payload,
          slug: slug.trim() || undefined,
        });
      }
      window.dispatchEvent(new Event("formnexa:creator-updated"));
      router.push(localizedPath("/workspace", locale));
      router.refresh();
    } catch (caught) {
      setError(
        caught instanceof ApiError && caught.status === 401
          ? t("projectForm.loginError")
          : t("creator.error"),
      );
      setSaving(false);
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

      <div className="grid gap-5 sm:grid-cols-2">
        <label className="flex flex-col gap-2 sm:col-span-2">
          <span className="text-sm font-medium">{t("creator.displayName")}</span>
          <input
            name="display_name"
            value={displayName}
            onChange={(event) => setDisplayName(event.target.value)}
            required
            maxLength={120}
            autoComplete="nickname"
            className="h-10 rounded-md border border-border bg-bg px-3 text-sm text-foreground outline-none transition-colors focus:border-accent focus:ring-2 focus:ring-accent/30"
          />
        </label>

        <label className="flex flex-col gap-2">
          <span className="text-sm font-medium">{t("creator.slug")}</span>
          <input
            name="slug"
            value={slug}
            onChange={(event) => setSlug(event.target.value)}
            disabled={isEdit}
            placeholder={isEdit ? initial?.slug : undefined}
            required={!isEdit}
            minLength={3}
            maxLength={120}
            autoComplete="off"
            spellCheck={false}
            className="h-10 rounded-md border border-border bg-bg px-3 font-mono text-sm text-foreground outline-none transition-colors placeholder:text-faint focus:border-accent focus:ring-2 focus:ring-accent/30 disabled:bg-surface-2 disabled:text-muted"
          />
          <span className="text-xs text-muted">{t("creator.slugHint")}</span>
        </label>

        <label className="flex flex-col gap-2">
          <span className="text-sm font-medium">
            {t("creator.websiteLabel")}
          </span>
          <input
            name="website"
            type="url"
            value={website}
            onChange={(event) => setWebsite(event.target.value)}
            placeholder="https://example.com"
            className="h-10 rounded-md border border-border bg-bg px-3 text-sm text-foreground outline-none transition-colors placeholder:text-faint focus:border-accent focus:ring-2 focus:ring-accent/30"
          />
        </label>

        <label className="flex flex-col gap-2 sm:col-span-2">
          <span className="text-sm font-medium">
            {t("creator.profileImageLabel")}
          </span>
          <input
            name="profile_image_url"
            type="url"
            value={profileImageUrl}
            onChange={(event) => setProfileImageUrl(event.target.value)}
            placeholder="https://example.com/avatar.png"
            className="h-10 rounded-md border border-border bg-bg px-3 text-sm text-foreground outline-none transition-colors placeholder:text-faint focus:border-accent focus:ring-2 focus:ring-accent/30"
          />
          <span className="text-xs text-muted">{t("creator.profileImageHint")}</span>
        </label>

        <label className="flex flex-col gap-2 sm:col-span-2">
          <span className="text-sm font-medium">{t("creator.biographyLabel")}</span>
          <textarea
            name="biography"
            value={biography}
            onChange={(event) => setBiography(event.target.value)}
            rows={6}
            maxLength={5000}
            placeholder={t("creator.biographyHint")}
            className="rounded-md border border-border bg-bg px-3 py-2 text-sm text-foreground outline-none transition-colors placeholder:text-faint focus:border-accent focus:ring-2 focus:ring-accent/30"
          />
        </label>
      </div>

      <div className="mt-6 flex flex-wrap items-center gap-3 border-t border-border pt-5">
        <Button type="submit" disabled={saving}>
          {saving ? t("creator.saving") : t(isEdit ? "creator.save" : "creator.createProfile")}
        </Button>
        <Link
          href={localizedPath(isEdit ? "/workspace" : "/", locale)}
          className="inline-flex items-center gap-2 rounded-md px-3 py-2 text-sm text-muted transition-colors hover:bg-surface-2 hover:text-foreground"
        >
          <Icon name="x" className="h-4 w-4" />
          {t("common.cancel")}
        </Link>
      </div>
    </form>
  );
}