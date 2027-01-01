"use client";

import Image from "next/image";
import { useState } from "react";
import { Icon } from "../ui/icon";

type Props = {
  src: string | null;
  alt: string;
  priority: boolean;
  sizes: string;
};

// Keep this in sync with the remote image allowlist in next.config.ts.
function isCdnImage(src: string): boolean {
  try {
    const url = new URL(src);
    return (
      url.protocol === "https:" &&
      url.hostname === "cdn.formnexa.dev" &&
      url.port === "" &&
      !url.username &&
      !url.password
    );
  } catch {
    return false;
  }
}

function ModelPlaceholder() {
  return (
    <div
      data-testid="model-thumbnail-placeholder"
      aria-hidden="true"
      className="grid h-full w-full place-items-center bg-surface-2 text-muted model-placeholder"
    >
      <span className="grid h-20 w-20 place-items-center rounded-xl border border-border-strong bg-surface"><Icon name="cube" className="h-10 w-10" strokeWidth={1.2} /></span>
    </div>
  );
}

export function ModelThumbnail({ src, alt, priority, sizes }: Props) {
  const [failedSrc, setFailedSrc] = useState<string | null>(null);
  if (!src || failedSrc === src) return <ModelPlaceholder />;

  const onError = () => setFailedSrc(src);
  if (isCdnImage(src)) {
    if (process.env.NEXT_PUBLIC_FORMNEXA_OFFLINE_THUMBNAILS === "1") {
      return <ModelPlaceholder />;
    }
    return (
      <Image
        src={src}
        alt={alt}
        fill
        sizes={sizes}
        priority={priority}
        className="object-cover"
        onError={onError}
      />
    );
  }

  // Local API/file paths are delivered without image optimization so their
  // existing authorization and cache headers remain in control.
  if (src.startsWith("/") && !src.startsWith("//") && !src.includes("\\")) {
    return (
      <img
        src={src}
        alt={alt}
        loading={priority ? "eager" : "lazy"}
        decoding="async"
        className="h-full w-full object-cover"
        onError={onError}
      />
    );
  }

  return <ModelPlaceholder />;
}
