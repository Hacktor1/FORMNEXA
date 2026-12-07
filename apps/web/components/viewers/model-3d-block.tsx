"use client";

import dynamic from "next/dynamic";
import { useState } from "react";
import { Icon } from "../ui/icon";

const Model3DPreview = dynamic(
  () => import("./model-3d-preview").then((module) => module.Model3DPreview),
  {
    ssr: false,
    loading: () => (
      <div className="grid aspect-square place-items-center bg-surface-2 text-small text-muted">
        Načítá 3D náhled…
      </div>
    ),
  },
);

type Model3DBlockProps = {
  url: string | null;
  format: string | null;
  alt: string;
};

export function Model3DBlock({ url, format, alt }: Model3DBlockProps) {
  const [open, setOpen] = useState(false);

  if (!url) {
    return (
      <div className="grid aspect-square place-items-center rounded-xl border border-border bg-surface-2 p-6 text-center">
        <Icon name="cube" className="h-8 w-8 text-faint" />
        <p className="text-small mt-3 max-w-xs text-muted">
          3D náhled bude dostupný, když bude k modelu doplněn GLB/GLTF soubor
          {format ? ` (${format.toUpperCase()})` : ""}.
        </p>
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-xl border border-border bg-surface-2">
      {open ? (
        <Model3DPreview src={url} alt={alt} />
      ) : (
        <div className="grid aspect-square place-items-center p-6 text-center">
          <Icon name="cube" className="h-8 w-8 text-faint" />
          <p className="text-small mt-3 text-muted">
            3D náhled zatím není otevřený.
          </p>
          <button
            type="button"
            onClick={() => setOpen(true)}
            className="mt-3 rounded-md bg-accent px-3 py-1.5 text-xs font-medium text-accent-foreground transition-colors hover:bg-accent-strong focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/60"
          >
            Otevřít 3D náhled
          </button>
        </div>
      )}
    </div>
  );
}