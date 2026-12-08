import type { Metadata } from "next";
import { SiteHeader } from "../components/layout/site-header";
import { SiteFooter } from "../components/layout/site-footer";
import { getT } from "../lib/i18n/dictionaries";
import { getLocaleFromHeaders } from "../lib/i18n/headers";
import "./globals.css";

export async function generateMetadata(): Promise<Metadata> {
  const locale = await getLocaleFromHeaders();
  const t = getT(locale);

  return {
    title: t("meta.homeTitle"),
    description: t("meta.homeDescription"),
  };
}

export default async function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const locale = await getLocaleFromHeaders();

  return (
    <html lang={locale}>
      <body className="bg-bg text-foreground antialiased">
        <SiteHeader locale={locale} />
        <div className="flex min-h-screen flex-col">
          <div className="flex-1">{children}</div>
          <SiteFooter locale={locale} />
        </div>
      </body>
    </html>
  );
}