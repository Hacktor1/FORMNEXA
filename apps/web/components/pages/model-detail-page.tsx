import { ReportContent } from "./report-content";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ModelMedia } from "../../components/cards/model-card";
import { Model3DBlock } from "../../components/viewers/model-3d-block";
import { Badge } from "../../components/ui/badge";
import { ErrorState } from "../../components/ui/error-state";
import { Icon } from "../../components/ui/icon";
import { ApiError, fetchModel, type ModelDetail } from "../../lib/api";
import { categoryLabel } from "../../lib/categories";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import { formatBytes, formatDate } from "../../lib/i18n/format";
import type { Locale } from "../../lib/i18n/types";

function BackLink({ locale }: { locale: Locale }) {
  const t = getT(locale);

  return (
    <nav
      aria-label={t("nav.main")}
      className="flex items-center gap-2 text-xs text-muted"
    >
      <Link
        href={localizedPath("/explore", locale)}
        className="inline-flex items-center gap-2 transition-colors hover:text-foreground"
      >
        <Icon name="arrow-left" className="h-3.5 w-3.5" />
        {t("model.back")}
      </Link>
    </nav>
  );
}

export async function ModelDetailPage({
  locale,
  params,
}: {
  locale: Locale;
  params: Promise<{ slug: string }>;
}) {
  const t = getT(locale);
  const { slug } = await params;
  let model: ModelDetail | null = null;
  let hasError = false;

  try {
    model = await fetchModel(slug);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      notFound();
    }
    hasError = true;
  }

  if (hasError) {
    return (
      <main className="mx-auto w-full max-w-7xl px-4 py-8 sm:px-6 sm:py-12 lg:px-8">
        <BackLink locale={locale} />
        <div className="mt-8">
          <ErrorState
            title={t("model.errorTitle")}
            description={t("model.errorDescription")}
            actionLabel={t("model.retry")}
            actionHref={localizedPath(
              `/models/${encodeURIComponent(slug)}`,
              locale,
            )}
          />
        </div>
      </main>
    );
  }

  if (!model) {
    notFound();
  }

  return (
    <main className="mx-auto w-full max-w-7xl px-4 py-8 sm:px-6 sm:py-12 lg:px-8">
      <BackLink locale={locale} />
      <div className="mt-8 grid gap-8 lg:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)] lg:items-start">
        <div className="flex flex-col gap-6">
          {model.preview3d.url ? (
            <Model3DBlock
              url={model.preview3d.url}
              format={model.preview3d.format}
              alt={t("modelCard.preview", { title: model.title })}
              locale={locale}
              poster={model.thumbnail}
              defaultOpen
            />
          ) : (
            <div className="relative aspect-[4/3]">
              <ModelMedia
                model={model}
                locale={locale}
                priority={false}
                sizes="(min-width: 1024px) 45vw, 100vw"
              />
            </div>
          )}
        </div>

        <div className="flex flex-col gap-6">
          <div>
            <div className="flex flex-wrap gap-2">
              <Badge tone="neutral">
                {categoryLabel(model.category, locale)}
              </Badge>
              {model.license ? (
                <Badge tone="accent">{model.license.name}</Badge>
              ) : (
                <Badge tone="neutral">{t("model.licenseMissing")}</Badge>
              )}
            </div>
            <h1 className="text-h1 mt-3">{model.title}</h1>
            <p className="text-small mt-2 text-muted">
              {model.author ? (
                model.author_slug ? (
                  <Link
                    href={localizedPath(
                      `/creator/${encodeURIComponent(model.author_slug)}`,
                      locale,
                    )}
                    className="hover:underline"
                  >
                    {model.author}
                  </Link>
                ) : (
                  model.author
                )
              ) : (
                t("model.authorMissing")
              )}
            </p>
            <p className="text-lead mt-4">
              {model.description ?? t("model.descriptionMissing")}
            </p>
          </div>

          <dl className="grid gap-3 rounded-xl border border-border bg-surface p-4 text-small sm:grid-cols-2">
            <div>
              <dt className="text-faint">{t("model.slug")}</dt>
              <dd className="mt-0.5 break-all font-mono text-xs">
                {model.slug}
              </dd>
            </div>
            <div>
              <dt className="text-faint">{t("model.category")}</dt>
              <dd className="mt-0.5">
                {categoryLabel(model.category, locale)}
              </dd>
            </div>
            <div>
              <dt className="text-faint">{t("model.author")}</dt>
              <dd className="mt-0.5">
                {model.author ? (
                  model.author_slug ? (
                    <Link
                      href={localizedPath(
                        `/creator/${encodeURIComponent(model.author_slug)}`,
                        locale,
                      )}
                      className="hover:underline"
                    >
                      {model.author}
                    </Link>
                  ) : (
                    model.author
                  )
                ) : (
                  t("model.authorUnknown")
                )}
              </dd>
            </div>
            <div>
              <dt className="text-faint">{t("model.license")}</dt>
              <dd className="mt-0.5">
                {model.license?.name ?? t("model.licenseMissing")}
              </dd>
            </div>
            <div>
              <dt className="text-faint">{t("model.visibility")}</dt>
              <dd className="mt-0.5">
                {model.visibility === "public"
                  ? t("model.visibilityPublic")
                  : model.visibility}
              </dd>
            </div>
            <div>
              <dt className="text-faint">{t("model.created")}</dt>
              <dd className="mt-0.5">{formatDate(model.created_at, locale)}</dd>
            </div>
            <div>
              <dt className="text-faint">{t("model.updated")}</dt>
              <dd className="mt-0.5">{formatDate(model.updated_at, locale)}</dd>
            </div>
          </dl>

          <section className="rounded-xl border border-border bg-surface p-5">
            <h2 className="text-h3">{t("model.filesTitle")}</h2>
            {model.files.length === 0 ? (
              <p className="text-small mt-2 text-muted">
                {t("model.filesEmpty")}
              </p>
            ) : (
              <ul className="mt-3 divide-y divide-border overflow-hidden rounded-lg border border-border">
                {model.files.map((file: ModelDetail["files"][number]) => (
                  <li
                    key={file.id}
                    className="flex flex-wrap items-center justify-between gap-3 p-3"
                  >
                    <div>
                      <p className="text-small font-medium">{file.filename}</p>
                      <p className="text-meta text-faint">
                        {formatBytes(file.size, locale)}
                      </p>
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge tone="neutral">{file.format.toUpperCase()}</Badge>
                      {file.format === "glb" || file.format === "gltf" ? (
                        <Badge tone="accent">{t("model.files3d")}</Badge>
                      ) : null}
                      {file.download_url ? (
                        <a
                          href={file.download_url}
                          download
                          className="inline-flex items-center rounded-md border border-border px-2.5 py-1 text-xs font-medium text-foreground transition-colors hover:bg-surface-2"
                        >
                          {t("model.download")}
                        </a>
                      ) : (
                        <span className="text-xs text-faint">
                          {t("model.downloadUnavailable")}
                        </span>
                      )}
                      {file.preview_url ? (
                        <a
                          href={file.preview_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center rounded-md border border-border px-2.5 py-1 text-xs font-medium text-foreground transition-colors hover:bg-surface-2"
                        >
                          {t("model.preview")}
                        </a>
                      ) : null}
                    </div>
                  </li>
                ))}
              </ul>
            )}
            {model.preview3d.url === null ? (
              <p className="text-meta mt-3 text-faint">
                {t("model.preview3dNote")}
              </p>
            ) : null}
          </section>

          <section className="rounded-xl border border-border bg-surface p-5">
            <h2 className="text-h3">{t("model.licenseTitle")}</h2>
            {model.license ? (
              <>
                <dl className="mt-3 grid gap-3 text-small sm:grid-cols-2">
                  <div>
                    <dt className="text-faint">{t("model.commercialUse")}</dt>
                    <dd className="mt-0.5">
                      {model.license.commercial_use
                        ? t("modelCard.yes")
                        : t("modelCard.no")}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-faint">{t("model.modification")}</dt>
                    <dd className="mt-0.5">
                      {model.license.modification_allowed
                        ? t("modelCard.yes")
                        : t("modelCard.no")}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-faint">{t("model.attribution")}</dt>
                    <dd className="mt-0.5">
                      {model.license.attribution_required
                        ? t("modelCard.yes")
                        : t("modelCard.no")}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-faint">{t("model.licenseName")}</dt>
                    <dd className="mt-0.5">{model.license.name}</dd>
                  </div>
                </dl>
                {model.license.source_url ? (
                  <a
                    href={model.license.source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="mt-3 inline-flex items-center gap-1 text-xs text-accent-strong underline underline-offset-2"
                  >
                    {t("model.licenseTerms")}
                    <Icon name="external" className="h-3.5 w-3.5" />
                  </a>
                ) : (
                  <p className="text-meta mt-3 text-faint">
                    {t("model.noLicenseLink")}
                  </p>
                )}
              </>
            ) : (
              <p className="text-small mt-2 text-muted">
                {t("model.noLicense")}
              </p>
            )}
            <ReportContent key={model.slug} kind="model" slug={model.slug} locale={locale} />
          </section>
        </div>
      </div>
    </main>
  );
}
