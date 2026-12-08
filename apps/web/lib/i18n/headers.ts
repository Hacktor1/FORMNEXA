import { headers } from "next/headers";
import { DEFAULT_LOCALE, isLocale, type Locale } from "./types";

export async function getLocaleFromHeaders(
  headerList?: Headers,
): Promise<Locale> {
  const source = headerList ?? (await headers());
  const value = source.get("x-formnexa-locale");

  return isLocale(value) ? value : DEFAULT_LOCALE;
}