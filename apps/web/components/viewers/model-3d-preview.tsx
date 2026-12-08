"use client";

import "@google/model-viewer";
import { useLayoutEffect, useRef, useState } from "react";
import type { ComponentType, CSSProperties, Ref } from "react";
import { Icon } from "../ui/icon";
import { cx } from "../../lib/cx";
import { getT } from "../../lib/i18n/dictionaries";
import { DEFAULT_LOCALE, type Locale } from "../../lib/i18n/types";

type ModelViewerProps = {
  src: string;
  poster?: string;
  alt?: string;
  "aria-label"?: string;
  "camera-controls"?: boolean | string;
  "camera-orbit"?: string;
  "min-camera-orbit"?: string;
  "max-camera-orbit"?: string;
  "auto-rotate"?: boolean | string;
  "shadow-intensity"?: string;
  exposure?: string;
  loading?: string;
  className?: string;
  style?: CSSProperties;
  ref?: Ref<HTMLElement>;
};

const ModelViewer =
  "model-viewer" as unknown as ComponentType<ModelViewerProps>;

type Model3DPreviewProps = {
  src: string;
  alt: string;
  poster?: string | null;
  autoRotate?: boolean;
  locale?: Locale;
  className?: string;
};

type ListenerTarget = Pick<
  HTMLElement,
  "addEventListener" | "removeEventListener"
>;

export function attachViewerEvents(
  element: ListenerTarget,
  onLoad: () => void,
  onError: () => void,
): () => void {
  element.addEventListener("load", onLoad);
  element.addEventListener("error", onError);
  return () => {
    element.removeEventListener("load", onLoad);
    element.removeEventListener("error", onError);
  };
}

export function Model3DPreview({
  src,
  alt,
  poster,
  autoRotate = false,
  locale = DEFAULT_LOCALE,
  className,
}: Model3DPreviewProps) {
  const t = getT(locale);
  const ref = useRef<HTMLElement | null>(null);
  const [status, setStatus] = useState<"loading" | "loaded" | "error">(
    "loading",
  );
  const [attempt, setAttempt] = useState(0);

  // Layout effect runs before paint, so the listeners are attached before
  // the custom element can fire load/error for a fast or cached model.
  // (useEffect could miss a synchronous/cached load and leave the overlay stuck.)
  useLayoutEffect(() => {
    const element = ref.current;
    if (!element) {
      return;
    }
    return attachViewerEvents(
      element,
      () => setStatus("loaded"),
      () => setStatus("error"),
    );
  }, [src, attempt]);

  return (
    <div
      className={cx(
        "relative aspect-square w-full overflow-hidden rounded-xl border border-border bg-surface-2",
        className,
      )}
    >
      <ModelViewer
        ref={ref}
        key={attempt}
        src={src}
        poster={poster ?? undefined}
        alt={alt}
        aria-label={alt}
        camera-controls
        camera-orbit="0deg 75deg 105%"
        min-camera-orbit="auto"
        max-camera-orbit="auto"
        auto-rotate={autoRotate ? "" : undefined}
        shadow-intensity="1"
        exposure="1"
        loading="lazy"
        className="h-full w-full"
      />

      {status === "loading" ? (
        <div className="absolute inset-0 grid place-items-center bg-surface-2/80 text-small text-muted">
          {t("viewer.loading")}
        </div>
      ) : null}

      {status === "error" ? (
        <div
          role="alert"
          className="absolute inset-0 grid place-items-center bg-surface-2 p-6 text-center"
        >
          <div>
            <Icon name="alert" className="mx-auto h-6 w-6 text-danger" />
            <p className="text-small mt-2 text-muted">
              {t("viewer.error")}
            </p>
            <button
              type="button"
              onClick={() => {
                setStatus("loading");
                setAttempt((value) => value + 1);
              }}
              className="mt-3 rounded-md border border-border bg-surface px-3 py-1.5 text-xs font-medium text-foreground transition-colors hover:bg-surface-2"
            >
              {t("viewer.retry")}
            </button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
