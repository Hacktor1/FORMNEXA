"use client";

import dynamic from "next/dynamic";
import { useState } from "react";
import { Icon } from "../ui/icon";
import { getT } from "../../lib/i18n/dictionaries";
import { DEFAULT_LOCALE, type Locale } from "../../lib/i18n/types";

const Model3DPreview = dynamic(
  () => import("./model-3d-preview").then((module) => module.Model3DPreview),
  {
    ssr: false,
    loading: () => <div className="aspect-square" />,
  },
);

type Model3DBlockProps = {
  url: string | null;
  format: string | null;
  alt: string;
  locale?: Locale;
  poster?: string | null;
  /** Render the viewer immediately instead of behind an "Open" action. */
  defaultOpen?: boolean;
};

export function Model3DBlock({
  url,
  format,
  alt,
  locale = DEFAULT_LOCALE,
  poster = null,
  defaultOpen = false,
}: Model3DBlockProps) {
  const t = getT(locale);
  const [open, setOpen] = useState(defaultOpen);

  if (!url) {
    return (
      <div className="grid aspect-square place-items-center rounded-xl border border-border bg-surface-2 p-6 text-center">
        <Icon name="cube" className="h-8 w-8 text-faint" />
        <p className="text-small mt-3 max-w-xs text-muted">
          {t("viewer.notAvailable", {
            format: format ? ` (${format.toUpperCase()})` : "",
          })}
        </p>
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-xl border border-border bg-surface-2">
      {open ? (
        <Model3DPreview src={url} alt={alt} poster={poster} locale={locale} />
      ) : (
        <div className="grid aspect-square place-items-center p-6 text-center">
          <Icon name="cube" className="h-8 w-8 text-faint" />
          <p className="text-small mt-3 text-muted">{t("viewer.notOpen")}</p>
          <button
            type="button"
            onClick={() => setOpen(true)}
            className="mt-3 rounded-md bg-accent px-3 py-1.5 text-xs font-medium text-accent-foreground transition-colors hover:bg-accent-strong focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/60"
          >
            {t("viewer.openButton")}
          </button>
        </div>
      )}
    </div>
  );
}
