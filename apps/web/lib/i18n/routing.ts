import { DEFAULT_LOCALE, type Locale } from "./types";

type LocalePath = {
  locale: Locale;
  path: string;
};

export function localeFromPath(pathname: string): LocalePath {
  if (pathname === "/cs") {
    return { locale: "cs", path: "/" };
  }

  if (pathname.startsWith("/cs/")) {
    return { locale: "cs", path: pathname.slice(3) || "/" };
  }

  return { locale: DEFAULT_LOCALE, path: pathname === "" ? "/" : pathname };
}

export function localizedPath(path: string, locale: Locale): string {
  if (locale === "en") {
    return path;
  }

  if (path === "/cs" || path.startsWith("/cs/")) {
    return path;
  }

  return path === "/" ? "/cs" : `/cs${path}`;
}

export function switchLocalePath(
  pathname: string,
  nextLocale: Locale,
  search = "",
): string {
  const { path } = localeFromPath(pathname);
  return `${localizedPath(path, nextLocale)}${search ? `?${search}` : ""}`;
}