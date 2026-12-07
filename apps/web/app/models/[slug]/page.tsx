import Link from "next/link";
import { notFound } from "next/navigation";
import { ModelMedia } from "../../../components/cards/model-card";
import { Model3DBlock } from "../../../components/viewers/model-3d-block";
import { Badge } from "../../../components/ui/badge";
import { ErrorState } from "../../../components/ui/error-state";
import { Icon } from "../../../components/ui/icon";
import { ApiError, fetchModel, type ModelDetail } from "../../../lib/api";
import { categoryLabel } from "../../../lib/categories";
import { formatBytes } from "../../../lib/format";

function formatDate(value: string | null): string {
  if (!value) {
    return "—";
  }

  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? "—"
    : new Intl.DateTimeFormat("cs-CZ", {
        dateStyle: "long",
        timeStyle: "short",
      }).format(date);
}

export default async function ModelDetailPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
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

  if (!model) {
    notFound();
  }

  return (
    <main className="mx-auto w-full max-w-7xl px-4 py-8 sm:px-6 sm:py-12 lg:px-8">
      <nav aria-label="Navigace" className="flex items-center gap-2 text-xs text-muted">
        <Link
          href="/explore"
          className="inline-flex items-center gap-2 transition-colors hover:text-foreground"
        >
          <Icon name="arrow-left" className="h-3.5 w-3.5" />
          Zpět do knihovny
        </Link>
      </nav>

      {hasError ? (
        <div className="mt-8">
          <ErrorState
            title="Nepodařilo se načíst model"
            description="Zkontrolujte dostupnost API a zkuste to znovu. Pokud model existuje, zkuste po chvíli otevřít stránku znovu."
            actionLabel="Zkusit znovu"
            actionHref={`/models/${encodeURIComponent(slug)}`}
          />
        </div>
      ) : (
        <div className="mt-8 grid gap-8 lg:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)] lg:items-start">
          <div className="flex flex-col gap-6">
            <div className="overflow-hidden rounded-xl border border-border bg-surface-2">
              <div className="relative aspect-[4/3]">
                <ModelMedia
                  model={model}
                  priority={false}
                  sizes="(min-width: 1024px) 45vw, 100vw"
                />
              </div>
            </div>
            <Model3DBlock
              url={model.preview3d.url}
              format={model.preview3d.format}
              alt={`3D náhled modelu ${model.title}`}
            />
          </div>

          <div className="flex flex-col gap-6">
            <div>
              <div className="flex flex-wrap gap-2">
                <Badge tone="neutral">{categoryLabel(model.category)}</Badge>
                {model.license ? (
                  <Badge tone="accent">{model.license.name}</Badge>
                ) : (
                  <Badge tone="neutral">Licence není uvedena</Badge>
                )}
              </div>
              <h1 className="text-h1 mt-3">{model.title}</h1>
              <p className="text-small mt-2 text-muted">
                {model.author ?? "Autor není uveden"}
              </p>
              <p className="text-lead mt-4">
                {model.description ?? "Model nemá popis."}
              </p>
            </div>

            <dl className="grid gap-3 rounded-xl border border-border bg-surface p-4 text-small sm:grid-cols-2">
              <div>
                <dt className="text-faint">Slug</dt>
                <dd className="mt-0.5 break-all font-mono text-xs">{model.slug}</dd>
              </div>
              <div>
                <dt className="text-faint">Kategorie</dt>
                <dd className="mt-0.5">{categoryLabel(model.category)}</dd>
              </div>
              <div>
                <dt className="text-faint">Autor</dt>
                <dd className="mt-0.5">{model.author ?? "Neznámý"}</dd>
              </div>
              <div>
                <dt className="text-faint">Licence</dt>
                <dd className="mt-0.5">{model.license?.name ?? "Nedefinována"}</dd>
              </div>
              <div>
                <dt className="text-faint">Viditelnost</dt>
                <dd className="mt-0.5">
                  {model.visibility === "public" ? "Veřejný" : model.visibility}
                </dd>
              </div>
              <div>
                <dt className="text-faint">Vytvořeno</dt>
                <dd className="mt-0.5">{formatDate(model.created_at)}</dd>
              </div>
              <div>
                <dt className="text-faint">Aktualizováno</dt>
                <dd className="mt-0.5">{formatDate(model.updated_at)}</dd>
              </div>
            </dl>

            <section className="rounded-xl border border-border bg-surface p-5">
              <h2 className="text-h3">Soubory a formáty</h2>
              {model.files.length === 0 ? (
                <p className="text-small mt-2 text-muted">
                  Zatím není k dispozici žádný soubor.
                </p>
              ) : (
                <ul className="mt-3 divide-y divide-border overflow-hidden rounded-lg border border-border">
                  {model.files.map((file) => (
                    <li
                      key={file.id}
                      className="flex flex-wrap items-center justify-between gap-3 p-3"
                    >
                      <div>
                        <p className="text-small font-medium">{file.filename}</p>
                        <p className="text-meta text-faint">
                          {formatBytes(file.size)}
                        </p>
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge tone="neutral">
                          {file.format.toUpperCase()}
                        </Badge>
                        {file.format === "glb" || file.format === "gltf" ? (
                          <Badge tone="accent">3D soubor</Badge>
                        ) : null}
                      </div>
                    </li>
                  ))}
                </ul>
              )}
              {model.preview3d.url === null ? (
                <p className="text-meta mt-3 text-faint">
                  Veřejný odkaz na 3D soubor bude doplněn v následující etapě;
                  do té doby slouží pouze metadata souborů.
                </p>
              ) : null}
            </section>

            <section className="rounded-xl border border-border bg-surface p-5">
              <h2 className="text-h3">Licence</h2>
              {model.license ? (
                <>
                  <dl className="mt-3 grid gap-3 text-small sm:grid-cols-2">
                    <div>
                      <dt className="text-faint">Komerční využití</dt>
                      <dd className="mt-0.5">
                        {model.license.commercial_use ? "Ano" : "Ne"}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-faint">Změna</dt>
                      <dd className="mt-0.5">
                        {model.license.modification_allowed ? "Ano" : "Ne"}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-faint">Atribuce</dt>
                      <dd className="mt-0.5">
                        {model.license.attribution_required ? "Ano" : "Ne"}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-faint">Licenční název</dt>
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
                      Licenční podmínky
                      <Icon name="external" className="h-3.5 w-3.5" />
                    </a>
                  ) : (
                    <p className="text-meta mt-3 text-faint">
                      Přímý odkaz na licenční podmínky není dostupný.
                    </p>
                  )}
                </>
              ) : (
                <p className="text-small mt-2 text-muted">
                  Pro tento model zatím není určena licence.
                </p>
              )}
            </section>
          </div>
        </div>
      )}
    </main>
  );
}