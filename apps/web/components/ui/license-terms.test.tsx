import { renderToStaticMarkup } from "react-dom/server";
import { expect, it } from "vitest";
import { LicenseTerms } from "./license-terms";

const sa = { name: "CC BY-SA 4.0", commercial_use: true, modification_allowed: true,
  attribution_required: true, source_url: "https://creativecommons.org/licenses/by-sa/4.0/" };

for (const locale of ["en", "cs"] as const) {
  it(`links and explains ShareAlike in ${locale}`, () => {
    const html = renderToStaticMarkup(<LicenseTerms license={sa} locale={locale} />);
    expect(html).toContain(sa.source_url);
    expect(html).toContain(locale === "cs" ? "Zachování licence" : "ShareAlike");
  });
  it(`does not grant permissions from unknown metadata in ${locale}`, () => {
    for (const license of [null, { ...sa, name: "Custom" }, { ...sa, source_url: null }]) {
      const html = renderToStaticMarkup(<LicenseTerms license={license} locale={locale} />);
      expect(html).not.toMatch(/>Yes<|>Ano<|href=/);
      expect(html).toContain(locale === "cs" ? "nejsou potvrzené" : "unconfirmed");
    }
  });
}
