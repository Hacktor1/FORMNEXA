import type { LicenseInfo } from "../../lib/api";
import { getT } from "../../lib/i18n/dictionaries";
import type { Locale } from "../../lib/i18n/types";
import { Icon } from "./icon";

const officialTerms = new Map([
  ["CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"],
  ["CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0/"],
  ["CC BY-NC 4.0", "https://creativecommons.org/licenses/by-nc/4.0/"],
  ["CC0 1.0", "https://creativecommons.org/publicdomain/zero/1.0/"],
]);

export function LicenseTerms({ license, locale, compact = false }: {
  license: LicenseInfo | null;
  locale: Locale;
  compact?: boolean;
}) {
  const t = getT(locale);
  if (!license?.source_url || officialTerms.get(license.name) !== license.source_url ||
      [license.commercial_use, license.modification_allowed, license.attribution_required].some(value => typeof value !== "boolean")) {
    return <p className="mt-3 text-sm text-muted">{t("terms.unknown")}</p>;
  }
  const terms = [
    [t("projectDetail.licenseCommercial"), license.commercial_use],
    [t("modelCard.modification"), license.modification_allowed],
    [t("modelCard.attribution"), license.attribution_required],
  ] as const;
  return (
    <div className="mt-3 space-y-3">
      <dl className="grid grid-cols-[repeat(auto-fit,minmax(5rem,1fr))] gap-2 text-xs">
        {terms.map(([label, value]) => (
          <div key={label}>
            <dt className="text-muted">{label}</dt>
            <dd className="mt-1 font-medium text-foreground">{value ? t("modelCard.yes") : t("modelCard.no")}</dd>
          </div>
        ))}
      </dl>
      {license.name === "CC BY-SA 4.0" && (
        <p className="text-sm text-muted">{t("terms.shareAlike")}</p>
      )}
      {!compact && (
        <a href={license.source_url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-2 text-sm text-accent underline underline-offset-4">
          {license.name} · {t("model.licenseTerms")} <Icon name="external" className="h-4 w-4" />
        </a>
      )}
    </div>
  );
}
