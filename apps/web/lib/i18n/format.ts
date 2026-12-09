import { DEFAULT_LOCALE, type Locale } from "./types";
import { getT } from "./dictionaries";

type PluralCategory = "zero" | "one" | "two" | "few" | "many" | "other";

type PluralForms = Record<PluralCategory, string>;

const MODEL_PLURALS: Record<Locale, PluralForms> = {
  en: {
    zero: "models",
    one: "model",
    two: "models",
    few: "models",
    many: "models",
    other: "models",
  },
  cs: {
    zero: "modelů",
    one: "model",
    two: "modely",
    few: "modely",
    many: "modelů",
    other: "modelů",
  },
};

const PROJECT_PLURALS: Record<Locale, PluralForms> = {
  en: {
    zero: "projects",
    one: "project",
    two: "projects",
    few: "projects",
    many: "projects",
    other: "projects",
  },
  cs: {
    zero: "projektů",
    one: "projekt",
    two: "projekty",
    few: "projekty",
    many: "projektů",
    other: "projektů",
  },
};

const BYTE_UNITS = ["B", "KB", "MB", "GB", "TB"] as const;

function pluralize(locale: Locale, count: number, forms: PluralForms): string {
  if (locale === "cs") {
    // Czech: 1 / 2–4 / 5+. Node's ICU currently reports "other" for
    // 21, 31, 101, so use the CLDR forms explicitly for this locale.
    const normalized = Math.abs(Math.trunc(count));
    const mod100 = normalized % 100;
    const mod10 = normalized % 10;
    const category =
      normalized === 1 || (mod10 === 1 && mod100 !== 11)
        ? "one"
        : mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)
          ? "few"
          : "many";
    return forms[category];
  }

  return forms[new Intl.PluralRules(locale).select(count)] ?? forms.other;
}

function formatInteger(locale: Locale, value: number): string {
  return new Intl.NumberFormat(locale, { maximumFractionDigits: 0 }).format(value);
}

export function modelCountLabel(
  count: number,
  total?: number,
  locale: Locale = DEFAULT_LOCALE,
): string {
  const label = pluralize(locale, count, MODEL_PLURALS[locale]);
  const totalPart = total !== undefined && total > count ? ` ${getT(locale)("common.of")} ${formatInteger(locale, total)}` : "";

  return `${formatInteger(locale, count)} ${label}${totalPart}`;
}

export function projectCountLabel(
  count: number,
  locale: Locale = DEFAULT_LOCALE,
): string {
  return `${formatInteger(locale, count)} ${pluralize(locale, count, PROJECT_PLURALS[locale])}`;
}

export function modelRangeLabel(
  offset: number,
  limit: number,
  total: number,
  locale: Locale = DEFAULT_LOCALE,
): string {
  if (total <= 0) {
    return `${formatInteger(locale, total)} ${pluralize(locale, total, MODEL_PLURALS[locale])}`;
  }

  const start = offset + 1;
  const end = Math.min(offset + limit, total);
  return `${formatInteger(locale, start)}–${formatInteger(locale, end)} ${getT(locale)("common.of")} ${formatInteger(locale, total)}`;
}

export function formatBytes(bytes: number, locale: Locale = DEFAULT_LOCALE): string {
  if (!Number.isFinite(bytes) || bytes <= 0) {
    return `${formatInteger(locale, 0)} B`;
  }

  const exponent = Math.min(
    BYTE_UNITS.length - 1,
    Math.floor(Math.log10(bytes) / 3),
  );
  const value = bytes / 1024 ** exponent;
  const maxFractionDigits = exponent === 0 || value >= 10 ? 0 : 1;
  const number = new Intl.NumberFormat(locale, {
    maximumFractionDigits: maxFractionDigits,
    minimumFractionDigits: 0,
  }).format(value);

  return `${number} ${BYTE_UNITS[exponent]}`;
}

export function formatDate(
  value: string | null | undefined,
  locale: Locale = DEFAULT_LOCALE,
): string {
  if (!value) {
    return "—";
  }

  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return "—";
  }

  return new Intl.DateTimeFormat(locale, {
    dateStyle: "long",
    timeStyle: "short",
  }).format(date);
}