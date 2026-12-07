import type { Metadata } from "next";
import { SiteHeader } from "../components/layout/site-header";
import { SiteFooter } from "../components/layout/site-footer";
import "./globals.css";

export const metadata: Metadata = {
  title: "FORMNEXA — 3D modelová knihovna",
  description:
    "Objevujte, vyhledávejte a prohlížejte 3D modely s přehlednými metadata a kategoriemi.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="cs">
      <body className="bg-bg text-foreground antialiased">
        <SiteHeader />
        <div className="flex min-h-screen flex-col">
          <div className="flex-1">{children}</div>
          <SiteFooter />
        </div>
      </body>
    </html>
  );
}