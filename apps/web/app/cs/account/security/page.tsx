import type { Metadata } from "next";
import { AccountSecurityPage } from "../../../../components/pages/account-security-page";
import { pageMetadata } from "../../../../lib/i18n/metadata";

export const dynamic = "force-dynamic";

export const metadata: Metadata = pageMetadata(
  "cs",
  "/account/security",
  "meta.accountSecurityTitle",
  "meta.accountSecurityDescription",
);

export default async function AccountSecurityPageRoute() {
  return <AccountSecurityPage locale="cs" />;
}