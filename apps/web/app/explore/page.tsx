import type { Metadata } from "next";
import { ExplorePage, type SearchParams } from "../../components/pages/explore-page";
import { pageMetadata } from "../../lib/i18n/metadata";

export const dynamic = "force-dynamic";

export const metadata: Metadata = pageMetadata(
  "en",
  "/explore",
  "meta.exploreTitle",
  "meta.exploreDescription",
);

export default async function ExploreRoute({
  searchParams,
}: {
  searchParams: SearchParams;
}) {
  return <ExplorePage locale="en" searchParams={searchParams} />;
}