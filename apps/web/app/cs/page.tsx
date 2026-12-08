import type { Metadata } from "next";
import { HomePage } from "../../components/pages/home-page";
import { pageMetadata } from "../../lib/i18n/metadata";

export const dynamic = "force-dynamic";

export const metadata: Metadata = pageMetadata(
  "cs",
  "/",
  "meta.homeTitle",
  "meta.homeDescription",
);

export default async function HomeRoute() {
  return <HomePage locale="cs" />;
}