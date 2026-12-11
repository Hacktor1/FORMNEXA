"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import {
  ApiError,
  type CatalogResponse,
  type ModelDetail,
} from "../../lib/api";
import {
  clientCreateModel,
  clientUpdateModel,
  fetchProjectCatalog,
} from "../../lib/client-api";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";
import { Button } from "../ui/button";

type ModelFormModel = Pick<
  ModelDetail,
  "slug" | "title" | "description" | "category" | "license" | "status"
>;

type ModelFormProps = {
  locale: Locale;
  model?: ModelFormModel | null;
  onSaved: (model: ModelDetail) => void;
};

function modelSubmitError(error: unknown, t: ReturnType<typeof getT>): string {
  if (error instanceof ApiError) {
    if (error.status === 401) return t("modelForm.loginError");
    if (error.status === 409) return t("modelForm.conflict");
    if (error.status === 422) return t("modelForm.validationError");
  }
  return t("modelForm.saveError");
}

export function ModelForm({
  locale,
  model,
  onSaved,
}: ModelFormProps) {
  const t = getT(locale);
  const router = useRouter();
  const isEdit = Boolean(model);
  const [title, setTitle] = useState(model?.title ?? "");
  const [slug, setSlug] = useState(model?.slug ?? "");
  const [description, setDescription] = useState(model?.description ?? "");
  const [catalog, setCatalog] = useState<CatalogResponse | null>(null);
  const [categoryId, setCategoryId] = useState<number | null>(null);
  const [licenseId, setLicenseId] = useState<number | null>(null);
  const [catalogLoading, setCatalogLoading] = useState(true);
  const [catalogError, setCatalogError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const catalogErrorMessage = t("modelForm.catalogError");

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
            (category) => category.slug === model?.category,
          )?.id ?? null,
        );
        setLicenseId(
          nextCatalog.licenses.find(
            (license) => license.name === model?.license?.name,
          )?.id ?? null,
        );
      })
      .catch(() => {
        if (active) setCatalogError(catalogErrorMessage);
      })
      .finally(() => {
        if (active) setCatalogLoading(false);
      });
    return () => {
      active = false;
    };
  }, [model?.slug, model?.category, model?.license?.name, catalogErrorMessage]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError(null);

    try {
      if (isEdit && model) {
        const saved = await clientUpdateModel(model.slug, {
          title: title.trim(),
          description: description.trim() || null,
          category_id: categoryId,
          license_id: licenseId,
        });
        onSaved(saved);
        router.refresh();
      } else {
        const created = await clientCreateModel({
          title: title.trim(),
          slug: slug.trim() || undefined,
          description: description.trim() || null,
          category_id: categoryId,
          license_id: licenseId,
        });
        onSaved(created);
        router.push(localizedPath(`/workspace/models/${created.slug}/edit`, locale));
        router.refresh();
      }
    } catch (caught) {
      setError(modelSubmitError(caught, t));
      setSaving(false);
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-2xl border border-border bg-surface p-6 shadow-sm sm:p-8"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-h3">
            {isEdit ? t("modelForm.editTitle") : t("modelForm.newTitle")}
          </h2>
          <p className="text-small mt-1 text-muted">
            {isEdit
              ? t("modelForm.editHint")
              : t("modelForm.createHint")}
          </p>
        </div>
        <Link
          href={localizedPath("/workspace/models", locale)}
          className="text-sm font-medium text-accent-strong hover:underline"
        >
          {t("modelForm.backToModels")}
        </Link>
      </div>

      {error ? (
        <div
          role="alert"
          className="mt-5 rounded-lg border border-danger/30 bg-danger/10 px-4 py-3 text-sm text-danger"
        >
          {error}
        </div>
      ) : null}
      {catalogError ? (
        <div
          role="status"
          className="mt-5 rounded-lg border border-warning/30 bg-warning/10 px-4 py-3 text-sm text-warning"
        >
          {catalogError}
        </div>
      ) : null}

      <div className="mt-6 grid gap-5 sm:grid-cols-2">
        <label className="flex flex-col gap-2 sm:col-span-2">
          <span className="text-sm font-medium">{t("modelForm.titleLabel")}</span>
          <input
            name="title"
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            required
            maxLength={220}
            placeholder={t("modelForm.titlePlaceholder")}
            className="h-10 rounded-md border border-border bg-bg px-3 text-sm text-foreground outline-none transition-colors placeholder:text-faint focus:border-accent focus:ring-2 focus:ring-accent/30"
          />
        </label>

        <label className="flex flex-col gap-2">
          <span className="text-sm font-medium">{t("modelForm.slugLabel")}</span>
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
                placeholder={t("modelForm.slugPlaceholder")}
                minLength={3}
                maxLength={120}
                autoComplete="off"
                spellCheck={false}
                className="h-10 rounded-md border border-border bg-bg px-3 font-mono text-sm text-foreground outline-none transition-colors placeholder:font-sans placeholder:text-faint focus:border-accent focus:ring-2 focus:ring-accent/30"
              />
              <span className="text-xs text-muted">
                {t("modelForm.slugHint")}
              </span>
            </>
          )}
        </label>

        <label className="flex flex-col gap-2">
          <span className="text-sm font-medium">
            {t("modelForm.categoryLabel")}
          </span>
          <select
            name="category_id"
            value={categoryId === null ? "" : String(categoryId)}
            onChange={(event) =>
              setCategoryId(event.target.value ? Number(event.target.value) : null)
            }
            disabled={catalogLoading}
            className="h-10 rounded-md border border-border bg-bg px-3 text-sm text-foreground outline-none transition-colors focus:border-accent focus:ring-2 focus:ring-accent/30 disabled:opacity-60"
          >
            <option value="">{t("modelForm.noCategory")}</option>
            {(catalog?.categories ?? []).map((category) => (
              <option key={category.id} value={String(category.id)}>
                {category.name}
              </option>
            ))}
          </select>
        </label>

        <label className="flex flex-col gap-2">
          <span className="text-sm font-medium">{t("modelForm.licenseLabel")}</span>
          <select
            name="license_id"
            value={licenseId === null ? "" : String(licenseId)}
            onChange={(event) =>
              setLicenseId(event.target.value ? Number(event.target.value) : null)
            }
            disabled={catalogLoading}
            className="h-10 rounded-md border border-border bg-bg px-3 text-sm text-foreground outline-none transition-colors focus:border-accent focus:ring-2 focus:ring-accent/30 disabled:opacity-60"
          >
            <option value="">{t("modelForm.noLicense")}</option>
            {(catalog?.licenses ?? []).map((license) => (
              <option key={license.id} value={String(license.id)}>
                {license.name}
              </option>
            ))}
          </select>
        </label>

        <label className="flex flex-col gap-2 sm:col-span-2">
          <span className="text-sm font-medium">
            {t("modelForm.descriptionLabel")}
          </span>
          <textarea
            name="description"
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            maxLength={20000}
            rows={6}
            placeholder={t("modelForm.descriptionPlaceholder")}
            className="rounded-md border border-border bg-bg px-3 py-2 text-sm text-foreground outline-none transition-colors placeholder:text-faint focus:border-accent focus:ring-2 focus:ring-accent/30"
          />
        </label>
      </div>

      <div className="mt-6 flex flex-wrap items-center gap-3">
        <Button type="submit" variant="primary" disabled={saving}>
          {saving
            ? t("modelForm.saving")
            : isEdit
              ? t("modelForm.save")
              : t("modelForm.create")}
        </Button>
        <Button
          type="button"
          variant="ghost"
          onClick={() => router.push(localizedPath("/workspace/models", locale))}
        >
          {t("modelForm.cancel")}
        </Button>
      </div>

      <p className="mt-4 text-xs text-faint">
        {isEdit
          ? t("modelForm.publishedNote", {
              status:
                model?.status === "published"
                  ? t("modelStatus.published")
                  : t("modelStatus.draft"),
            })
          : t("modelForm.createNote")}
      </p>
    </form>
  );
}