import type { Metadata } from "next";
import { AccountPage } from "../../../components/pages/account-page";
import { pageMetadata } from "../../../lib/i18n/metadata";

export const dynamic = "force-dynamic";

export const metadata: Metadata = pageMetadata(
  "cs",
  "/account",
  "meta.accountTitle",
  "meta.accountDescription",
);

export default async function AccountPageRoute() {
  return <AccountPage locale="cs" />;
}