const AUTH_PATHS = [
  "/login",
  "/register",
  "/forgot-password",
  "/reset-password",
  "/verify-email",
] as const;

function isAuthPath(pathname: string): boolean {
  return AUTH_PATHS.some(
    (path) => pathname === path || pathname.startsWith(`${path}/`),
  );
}

/**
 * Return a same-origin path suitable for redirecting after login.
 * External URLs, protocol-relative URLs and auth pages fall back to `fallback`.
 */
export function safeNextPath(
  value: string | null | undefined,
  fallback = "/",
): string {
  const trimmed = value?.trim();

  if (!trimmed) {
    return fallback;
  }

  if (
    trimmed.includes("\\") ||
    trimmed.includes("://") ||
    trimmed.startsWith("//") ||
    /[\u0000-\u001f]/.test(trimmed)
  ) {
    return fallback;
  }

  if (!trimmed.startsWith("/")) {
    return fallback;
  }

  try {
    const base = "https://formnexa.local";
    const parsed = new URL(trimmed, base);
    if (parsed.origin !== base) {
      return fallback;
    }
    if (isAuthPath(parsed.pathname)) {
      return fallback;
    }
    return `${parsed.pathname}${parsed.search}${parsed.hash}`;
  } catch {
    return fallback;
  }
}

export function firstParam(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

export function safeNextFromParams(
  params: { next?: string | string[]; redirect?: string | string[] },
  fallback = "/",
): string {
  return safeNextPath(firstParam(params.next) ?? firstParam(params.redirect), fallback);
}