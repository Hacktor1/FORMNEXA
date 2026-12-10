import { redirect } from "next/navigation";
import { ApiError } from "./api";
import {
  fetchMyCreator,
  getServerSession,
  type MeSession,
} from "./server-api";
import { localizedPath } from "./i18n/routing";
import type { Locale } from "./i18n/types";

function redirectToLogin(locale: Locale, nextPath: string): never {
  const next = encodeURIComponent(localizedPath(nextPath, locale));
  redirect(`${localizedPath("/login", locale)}?next=${next}`);
}

export async function requireSession(
  locale: Locale,
  nextPath: string,
): Promise<MeSession> {
  const session = await getServerSession();
  if (!session) {
    redirectToLogin(locale, nextPath);
  }
  return session;
}

export async function requireCreatorProfile(
  locale: Locale,
  nextPath: string,
): Promise<MeSession> {
  const session = await requireSession(locale, nextPath);

  try {
    const creator = await fetchMyCreator();
    if (!creator) {
      redirect(localizedPath("/creator/edit", locale));
    }
    return session;
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      redirectToLogin(locale, nextPath);
    }
    throw error;
  }
}