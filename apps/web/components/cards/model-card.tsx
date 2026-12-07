import Image from "next/image";
import type { ReactNode } from "react";
import type { ModelCardData } from "../../lib/api";
import { buildExploreHref } from "../../lib/explore-href";
import { categoryLabel } from "../../lib/categories";
import { cx } from "../../lib/cx";
import { Badge } from "../ui/badge";
import { ButtonLink } from "../ui/button-link";
import { Icon } from "../ui/icon";

function isHttpUrl(value: string | null | undefined): value is string {
  return Boolean(value && /^https?:\/\//i.test(value));
}

function ModelPlaceholder() {
  return (
    <div className="grid h-full w-full place-items-center bg-surface-2 text-faint">
      <Icon name="cube" className="h-8 w-8" />
    </div>
  );
}

export function ModelMedia({
  model,
  priority,
  sizes,
}: {
  model: ModelCardData;
  priority: boolean;
  sizes: string;
}) {
  if (!model.thumbnail) {
    return <ModelPlaceholder />;
  }

  if (isHttpUrl(model.thumbnail)) {
    return (
      <Image
        src={model.thumbnail}
        alt={`Náhled modelu ${model.title}`}
        fill
        sizes={sizes}
        priority={priority}
        className="object-cover"
      />
    );
  }

  return (
    <img
      src={model.thumbnail}
      alt={`Náhled modelu ${model.title}`}
      loading={priority ? "eager" : "lazy"}
      decoding="async"
      className="h-full w-full object-cover"
    />
  );
}

export type ModelCardProps = {
  model: ModelCardData;
  /** Replace the thumbnail with a future viewer or custom preview. */
  preview?: ReactNode;
  priority?: boolean;
  sizes?: string;
  showDescription?: boolean;
  showLicenseTerms?: boolean;
  className?: string;
};

export function ModelCard({
  model,
  preview,
  priority = false,
  sizes = "(max-width: 640px) 100vw, (max-width: 1280px) 50vw, 33vw",
  showDescription = true,
  showLicenseTerms = true,
  className,
}: ModelCardProps) {
  return (
    <article
      className={cx(
        "group flex flex-col overflow-hidden rounded-xl border border-border bg-surface transition-colors hover:border-border-strong hover:bg-surface-2/40",
        className,
      )}
    >
      <div className="relative aspect-[4/3] overflow-hidden bg-surface-2">
        {preview ?? <ModelMedia model={model} priority={priority} sizes={sizes} />}
        <div className="pointer-events-none absolute inset-x-0 top-0 flex flex-wrap items-start justify-between gap-2 p-3">
          <Badge tone="neutral" className="bg-surface/85 backdrop-blur">
            {categoryLabel(model.category)}
          </Badge>
          {model.license ? (
            <Badge tone="accent" className="bg-surface/85 backdrop-blur">
              {model.license.name}
            </Badge>
          ) : null}
        </div>
      </div>

      <div className="flex flex-1 flex-col gap-3 p-4 sm:p-5">
        <div>
          <h3 className="text-h3">{model.title}</h3>
          <p className="text-meta mt-1 break-all">{model.slug}</p>
        </div>

        {model.author ? (
          <p className="text-small flex items-center gap-2 text-muted">
            <Icon name="user" className="h-4 w-4 shrink-0 text-faint" />
            <span>{model.author}</span>
          </p>
        ) : null}

        {showDescription && model.description ? (
          <p className="text-small line-clamp-3">{model.description}</p>
        ) : null}

        {showLicenseTerms && model.license ? (
          <dl className="mt-auto grid grid-cols-3 gap-2 border-t border-border pt-3 text-meta">
            <div>
              <dt className="text-faint">Komerční</dt>
              <dd className="mt-0.5 text-foreground">
                {model.license.commercial_use ? "Ano" : "Ne"}
              </dd>
            </div>
            <div>
              <dt>Změna</dt>
              <dd className="mt-0.5 text-foreground">
                {model.license.modification_allowed ? "Ano" : "Ne"}
              </dd>
            </div>
            <div>
              <dt>Atribuce</dt>
              <dd className="mt-0.5 text-foreground">
                {model.license.attribution_required ? "Ano" : "Ne"}
              </dd>
            </div>
          </dl>
        ) : null}

        <div className="mt-1 flex items-center justify-between gap-3">
          {model.category ? (
            <ButtonLink
              href={buildExploreHref({ category: model.category })}
              variant="ghost"
              size="sm"
              className="shrink-0"
            >
              Kategorie
              <Icon name="arrow-right" className="h-3.5 w-3.5" />
            </ButtonLink>
          ) : (
            <span className="text-meta">Bez kategorie</span>
          )}
          <ButtonLink
            href={`/models/${encodeURIComponent(model.slug)}`}
            variant="primary"
            size="sm"
            className="shrink-0"
          >
            Detail
            <Icon name="arrow-right" className="h-3.5 w-3.5" />
          </ButtonLink>
        </div>
      </div>
    </article>
  );
}