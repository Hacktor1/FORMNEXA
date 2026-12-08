import Link from "next/link";
import type { ReactNode } from "react";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";

type AuthCardProps = {
  locale: Locale;
  eyebrow: string;
  title: string;
  description: string;
  children: ReactNode;
  footer?: ReactNode;
};

export function AuthCard({
  locale,
  eyebrow,
  title,
  description,
  children,
  footer,
}: AuthCardProps) {
  return (
    <div className="bg-bg px-4 py-10 sm:px-6 lg:px-8">
      <div className="mx-auto w-full max-w-md">
        <Link
          href={localizedPath("/", locale)}
          className="inline-flex items-center gap-2 text-sm font-semibold tracking-[0.18em] text-foreground"
        >
          FORMNEXA
        </Link>
        <section className="panel mt-6 p-6 sm:p-8" aria-labelledby="auth-title">
          <p className="text-eyebrow text-accent">{eyebrow}</p>
          <h1 id="auth-title" className="text-h2 mt-3">
            {title}
          </h1>
          <p className="text-small mt-2 text-muted">{description}</p>
          <div className="mt-6">{children}</div>
          {footer ? (
            <div className="mt-6 border-t border-border pt-5 text-sm text-muted">
              {footer}
            </div>
          ) : null}
        </section>
      </div>
    </div>
  );
}