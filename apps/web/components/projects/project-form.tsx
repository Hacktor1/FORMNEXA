"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import {
  ApiError,
  type CatalogResponse,
  type ProjectDetail,
  type ProjectVisibility,
} from "../../lib/api";
import {
  clientCreateProject,
  clientUpdateProject,
  fetchProjectCatalog,
} from "../../lib/client-api";
import { Button } from "../ui/button";
import { Icon } from "../ui/icon";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";

export function ProjectForm({
  locale,
  project,
}: {
  locale: Locale;
  project?: ProjectDetail;
}) {
  const t = getT(locale);
  const router = useRouter();
  const isEdit = Boolean(project);
  const [title, setTitle] = useState(project?.title ?? "");
  const [slug, setSlug] = useState(project?.slug ?? "");
  const [summary, setSummary] = useState(project?.summary ?? "");
  const [description, setDescription] = useState(project?.description ?? "");
  const [visibility, setVisibility] = useState<ProjectVisibility>(
    project?.visibility ?? "private",
  );
  const [catalog, setCatalog] = useState<CatalogResponse | null>(null);
  const [categoryId, setCategoryId] = useState<number | null>(null);
  const [licenseId, setLicenseId] = useState<number | null>(null);
  const [catalogLoading, setCatalogLoading] = useState(true);
  const [catalogError, setCatalogError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setCatalogLoading(true);
    setCatalogError(null);
    fetchProjectCatalog()
      .then((nextCatalog) => {
        if (!active) return;
        setCatalog(nextCatalog);
        setCategoryId(
          nextCatalog.categories.find(
            (category) => category.slug === project?.category?.slug,
          )?.id ?? null,
        );
        setLicenseId(
          nextCatalog.licenses.find(
            (license) => license.name === project?.license?.name,
          )?.id ?? null,
        );
      })
      .catch(() => {
        if (active) setCatalogError(t("projectForm.catalogError"));
      })
      .finally(() => {
        if (active) setCatalogLoading(false);
      });
    return () => {
      active = false;
    };
  }, [project?.slug]);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError(null);

    try {
      if (isEdit && project) {
        await clientUpdateProject(project.slug, {
          title: title.trim(),
          summary: summary.trim() || null,
          description: description.trim() || null,
          visibility,
          category_id: categoryId,
          license_id: project.lineage?.length ? undefined : licenseId,
        });
      } else {
        await clientCreateProject({
          title: title.trim(),
          slug: slug.trim() || undefined,
          summary: summary.trim() || undefined,
          description: description.trim() || undefined,
          category_id: categoryId,
          license_id: licenseId,
        });
      }
      router.push(localizedPath("/workspace", locale));
      router.refresh();
    } catch (caught) {
      setError(
        caught instanceof ApiError && caught.status === 401
          ? t("projectForm.loginError")
          : t("projectForm.error"),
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
      {catalogError ? (
        <div
          role="status"
          className="mb-5 rounded-lg border border-warning/30 bg-warning/10 px-4 py-3 text-sm text-warning"
        >
          {catalogError}
        </div>
      ) : null}

      <div className="grid gap-5 sm:grid-cols-2">
        <label className="flex flex-col gap-2 sm:col-span-2">
          <span className="text-sm font-medium">{t("projectForm.titleLabel")}</span>
          <input
            name="title"
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            required
            maxLength={160}
            placeholder={t("projectForm.titlePlaceholder")}
            className="h-10 rounded-md border border-border bg-bg px-3 text-sm text-foreground outline-none transition-colors placeholder:text-faint focus:border-accent focus:ring-2 focus:ring-accent/30"
          />
        </label>

        <label className="flex flex-col gap-2">
          <span className="text-sm font-medium">{t("projectForm.slugLabel")}</span>
          {isEdit ? (
            <input
              value={slug}
              readOnly
              disabled
              className="h-10 rounded-md border border-border bg-surface-2 px-3 font-mono text-sm text-muted outline-none"
            />
          ) : (
            <>
              <input
                name="slug"
                value={slug}
                onChange={(event) => setSlug(event.target.value)}
                placeholder={t("project.slugHint")}
                minLength={3}
                maxLength={120}
                autoComplete="off"
                spellCheck={false}
                className="h-10 rounded-md border border-border bg-bg px-3 font-mono text-sm text-foreground outline-none transition-colors placeholder:font-sans placeholder:text-faint focus:border-accent focus:ring-2 focus:ring-accent/30"
              />
              <span className="text-xs text-muted">{t("project.slugHint")}</span>
            </>
          )}
        </label>

        <label className="flex flex-col gap-2">
          <span className="text-sm font-medium">{t("projectForm.visibilityLabel")}</span>
          <select
            name="visibility"
            value={visibility}
            onChange={(event) => setVisibility(event.target.value as ProjectVisibility)}
            className="h-10 rounded-md border border-border bg-bg px-3 text-sm text-foreground outline-none transition-colors focus:border-accent focus:ring-2 focus:ring-accent/30"
          >
            <option value="private">{t("project.private")}</option>
            <option value="unlisted">{t("project.unlisted")}</option>
            <option value="public">{t("project.public")}</option>
          </select>
          <span className="text-xs text-muted">{t("project.visibilityHint")}</span>
        </label>

        <label className="flex flex-col gap-2">
          <span className="text-sm font-medium">{t("projectForm.categoryLabel")}</span>
          <select
            name="category_id"
            value={categoryId ?? ""}
            onChange={(event) =>
              setCategoryId(event.target.value ? Number(event.target.value) : null)
            }
            disabled={catalogLoading}
            className="h-10 rounded-md border border-border bg-bg px-3 text-sm text-foreground outline-none transition-colors focus:border-accent focus:ring-2 focus:ring-accent/30 disabled:opacity-60"
          >
            <option value="">{t("projectForm.noCategory")}</option>
            {catalog?.categories.map((category) => (
              <option key={category.id} value={category.id}>
                {category.name}
              </option>
            ))}
          </select>
          <span className="text-xs text-muted">{t("projectForm.categoryHint")}</span>
        </label>

        <label className="flex flex-col gap-2">
          <span className="text-sm font-medium">{t("projectForm.licenseLabel")}</span>
          <select
            name="license_id"
            value={licenseId ?? ""}
            onChange={(event) =>
              setLicenseId(event.target.value ? Number(event.target.value) : null)
            }
            disabled={catalogLoading || Boolean(project?.lineage?.length)}
            className="h-10 rounded-md border border-border bg-bg px-3 text-sm text-foreground outline-none transition-colors focus:border-accent focus:ring-2 focus:ring-accent/30 disabled:opacity-60"
          >
            <option value="">{t("projectForm.noLicense")}</option>
            {catalog?.licenses.map((license) => (
              <option key={license.id} value={license.id}>
                {license.name}
              </option>
            ))}
          </select>
          <span className="text-xs text-muted">{t("projectForm.licenseHint")}</span>
        </label>

        <label className="flex flex-col gap-2 sm:col-span-2">
          <span className="text-sm font-medium">{t("projectForm.summaryLabel")}</span>
          <textarea
            name="summary"
            value={summary}
            onChange={(event) => setSummary(event.target.value)}
            rows={2}
            maxLength={500}
            placeholder={t("projectForm.summaryPlaceholder")}
            className="rounded-md border border-border bg-bg px-3 py-2 text-sm text-foreground outline-none transition-colors placeholder:text-faint focus:border-accent focus:ring-2 focus:ring-accent/30"
          />
        </label>

        <label className="flex flex-col gap-2 sm:col-span-2">
          <span className="text-sm font-medium">{t("projectForm.descriptionLabel")}</span>
          <textarea
            name="description"
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            rows={8}
            maxLength={20000}
            placeholder={t("projectForm.descriptionPlaceholder")}
            className="rounded-md border border-border bg-bg px-3 py-2 text-sm text-foreground outline-none transition-colors placeholder:text-faint focus:border-accent focus:ring-2 focus:ring-accent/30"
          />
        </label>
      </div>

      <div className="mt-6 flex flex-wrap items-center gap-3 border-t border-border pt-5">
        <Button type="submit" disabled={saving || catalogLoading}>
          {saving
            ? t(isEdit ? "projectForm.saving" : "projectForm.creating")
            : t(isEdit ? "projectForm.save" : "projectForm.create")}
        </Button>
        <Link
          href={localizedPath("/workspace", locale)}
          className="inline-flex items-center gap-2 rounded-md px-3 py-2 text-sm text-muted transition-colors hover:bg-surface-2 hover:text-foreground"
        >
          <Icon name="x" className="h-4 w-4" />
          {t("common.cancel")}
        </Link>
      </div>
    </form>
  );
}