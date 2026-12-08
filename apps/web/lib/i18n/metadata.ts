import type { Metadata } from "next";
import { getT, type MessageKey } from "./dictionaries";
import { localizedPath } from "./routing";
import { DEFAULT_LOCALE, type Locale } from "./types";

const SITE_URL = (
  process.env.NEXT_PUBLIC_SITE_URL ??
  process.env.VERCEL_URL ??
  "http://localhost:3000"
).replace(/\/$/, "");

function absoluteUrl(path: string): string {
  return new URL(path, SITE_URL).toString();
}

export function pageMetadata(
  locale: Locale,
  path: string,
  titleKey: MessageKey,
  descriptionKey: MessageKey,
  overrides?: { title?: string; description?: string },
): Metadata {
  const t = getT(locale);

  return {
    title: overrides?.title || t(titleKey),
    description: overrides?.description || t(descriptionKey),
    alternates: {
      canonical: absoluteUrl(localizedPath(path, locale)),
      languages: {
        en: absoluteUrl(localizedPath(path, "en")),
        cs: absoluteUrl(localizedPath(path, "cs")),
      },
    },
  };
}

export function siteMetadata(): Metadata {
  return {
    title: getT(DEFAULT_LOCALE)("meta.homeTitle"),
    description: getT(DEFAULT_LOCALE)("meta.homeDescription"),
  };
}