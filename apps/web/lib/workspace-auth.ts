import { redirect } from "next/navigation";
import { getServerSession, type MeSession } from "./server-api";
import { localizedPath } from "./i18n/routing";
import type { Locale } from "./i18n/types";

export async function requireSession(
  locale: Locale,
  nextPath: string,
): Promise<MeSession> {
  const session = await getServerSession();
  if (!session) {
    const next = encodeURIComponent(localizedPath(nextPath, locale));
    redirect(`${localizedPath("/login", locale)}?next=${next}`);
  }
  return session;
}